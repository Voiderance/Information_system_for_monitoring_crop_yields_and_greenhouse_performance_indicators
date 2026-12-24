"""UC-07 — уведомление о выходе показания за допустимые границы."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
import sqlite3
import sys


DATABASE = Path(__file__).with_name("alerts.sqlite3")
RECIPIENTS = {1: "agronom-1, operator-1"}
INDICATORS = ("temperature", "humidity", "illuminance")


def parse_measurement(args):
    if args.greenhouse < 1 or not args.sensor.strip():
        raise ValueError("Укажите положительный номер теплицы и ID датчика.")
    if not all(isfinite(number) for number in (args.value, args.minimum, args.maximum)):
        raise ValueError("Показание и границы должны быть конечными числами.")
    if args.minimum > args.maximum:
        raise ValueError("Нижняя граница не может быть выше верхней.")

    try:
        measured_at = datetime.fromisoformat(args.at)
        if "T" not in args.at or measured_at.utcoffset() is None:
            raise ValueError
        measured_at = measured_at.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        raise ValueError("Укажите время ISO 8601 с часовым поясом.") from None
    return measured_at


def process_measurement(connection, args):
    measured_at = parse_measurement(args)
    if args.value < args.minimum:
        direction = "ниже минимума"
    elif args.value > args.maximum:
        direction = "выше максимума"
    else:
        direction = None

    stream = (args.greenhouse, args.sensor.strip(), args.indicator)
    current = connection.execute("""
        SELECT id, direction, last_at
        FROM alerts
        WHERE greenhouse_id = ? AND sensor_id = ? AND indicator = ? AND active = 1
    """, stream).fetchone()

    if current and measured_at < current["last_at"]:
        return "Показание старше текущего отклонения. Уведомление не изменено."
    if current and direction == current["direction"]:
        connection.execute(
            "UPDATE alerts SET last_at = ?, value = ? WHERE id = ?",
            (measured_at, args.value, current["id"]),
        )
        return f"Отклонение уже зарегистрировано. Время уведомления № {current['id']} обновлено."
    if current:
        connection.execute("UPDATE alerts SET active = 0 WHERE id = ?", (current["id"],))
    if direction is None:
        return "Показание в допустимом диапазоне. Нового уведомления нет."

    recipient = RECIPIENTS.get(args.greenhouse, "administrator")
    status = "queued" if args.channel_down else "delivered"
    cursor = connection.execute("""
        INSERT INTO alerts (greenhouse_id, sensor_id, indicator, direction,
                            value, first_at, last_at, recipient, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (*stream, direction, args.value, measured_at, measured_at, recipient, status))

    message = (
        f"Уведомление № {cursor.lastrowid}. Теплица {stream[0]}, датчик {stream[1]}, "
        f"{stream[2]}: {args.value:g} ({direction}), время {measured_at}. Получатель: {recipient}."
    )
    if recipient == "administrator":
        message += " Ответственные за теплицу не назначены."
    if args.channel_down:
        message += " Канал недоступен. Уведомление добавлено в очередь."
    return message


def retry_delivery(connection):
    queued = connection.execute("""
        SELECT id, greenhouse_id, sensor_id, indicator, value, last_at, recipient
        FROM alerts
        WHERE status = 'queued'
        ORDER BY id
    """).fetchall()
    connection.execute("UPDATE alerts SET status = 'delivered' WHERE status = 'queued'")
    if not queued:
        return "Очередь пуста."
    return "\n".join(
        f"Доставлено № {row['id']} для {row['recipient']}. Теплица {row['greenhouse_id']}, "
        f"датчик {row['sensor_id']}, {row['indicator']}: {row['value']:g}, время {row['last_at']}."
        for row in queued
    )


def run_operation(operation):
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY,
                greenhouse_id INTEGER NOT NULL,
                sensor_id TEXT NOT NULL,
                indicator TEXT NOT NULL,
                direction TEXT NOT NULL,
                value REAL NOT NULL,
                first_at TEXT NOT NULL,
                last_at TEXT NOT NULL,
                recipient TEXT NOT NULL,
                status TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)
        return operation(connection)


def check_sensor_reading(reading, minimum, maximum):
    args = argparse.Namespace(
        greenhouse=reading["greenhouse_id"],
        sensor=reading["sensor_id"],
        indicator=reading["indicator"],
        value=reading["value"],
        minimum=minimum,
        maximum=maximum,
        at=reading["measured_at"],
        channel_down=False,
    )
    measured_at = parse_measurement(args)
    key = (args.greenhouse, args.sensor, args.indicator)

    def handle(connection):
        connection.execute("""
            CREATE TABLE IF NOT EXISTS sensor_progress (
                greenhouse_id INTEGER NOT NULL,
                sensor_id TEXT NOT NULL,
                indicator TEXT NOT NULL,
                last_at TEXT NOT NULL,
                PRIMARY KEY (greenhouse_id, sensor_id, indicator)
            )
        """)
        previous = connection.execute("""
            SELECT last_at FROM sensor_progress
            WHERE greenhouse_id = ? AND sensor_id = ? AND indicator = ?
        """, key).fetchone()
        if previous is not None and measured_at <= previous["last_at"]:
            return None

        message = process_measurement(connection, args)
        connection.execute("""
            INSERT INTO sensor_progress (greenhouse_id, sensor_id, indicator, last_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(greenhouse_id, sensor_id, indicator)
            DO UPDATE SET last_at = excluded.last_at
        """, (*key, measured_at))
        if reading["anomaly"]:
            return message
        return None

    return run_operation(handle)


def main():
    parser = argparse.ArgumentParser(description="Проверка порогов и создание уведомлений.")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="Сравнить показание с заданными порогами.")
    check.add_argument("greenhouse", type=int)
    check.add_argument("sensor")
    check.add_argument("indicator", choices=INDICATORS)
    check.add_argument("value", type=float)
    check.add_argument("minimum", type=float)
    check.add_argument("maximum", type=float)
    check.add_argument("at", help="Время ISO 8601 с часовым поясом.")
    check.add_argument("--channel-down", action="store_true", help="Имитирует недоступный канал.")
    commands.add_parser("retry", help="Повторно доставить уведомления из очереди.")
    args = parser.parse_args()

    try:
        if args.command == "check":
            message = run_operation(lambda connection: process_measurement(connection, args))
        else:
            message = run_operation(retry_delivery)
    except (ValueError, sqlite3.Error) as error:
        print(f"Операция отклонена. {error}", file=sys.stderr)
        return 1

    print(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
