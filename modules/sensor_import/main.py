"""UC-01 — приём пакета измерений от датчика."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import logging
from math import isfinite
from pathlib import Path
import sqlite3
import sys


MODULE_DIR = Path(__file__).parent
DATABASE = MODULE_DIR / "sensor_readings.sqlite3"
REGISTERED_SENSORS = {"S-01": 1, "S-02": 2}
LIMITS = {"temperature": (0, 50), "humidity": (0, 100), "illuminance": (0, 100_000)}


def parse_packet(packet):
    if not isinstance(packet, dict):
        raise ValueError("Пакет должен быть JSON-объектом.")
    sensor_id = packet.get("sensor_id")
    timestamp = packet.get("measured_at")
    readings = packet.get("readings")
    if not isinstance(sensor_id, str) or not sensor_id.strip():
        raise ValueError("В пакете отсутствует идентификатор датчика.")
    if not isinstance(timestamp, str) or "T" not in timestamp:
        raise ValueError("Укажите время измерения в формате ISO 8601.")
    try:
        measured_at = datetime.fromisoformat(timestamp)
        if measured_at.utcoffset() is None:
            raise ValueError
        measured_at = measured_at.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        raise ValueError("Укажите корректные дату, время и часовой пояс.") from None
    if not isinstance(readings, dict) or readings.keys() != LIMITS.keys():
        raise ValueError("Нужны температура, влажность и освещённость в readings.")

    checked = {}
    for indicator, value in readings.items():
        try:
            valid_number = type(value) in (int, float) and isfinite(value)
        except OverflowError:
            valid_number = False
        if not valid_number:
            raise ValueError(f"{indicator} должно быть конечным числом.")
        checked[indicator] = float(value)
    return sensor_id, measured_at, checked


def store_packet(packet):
    sensor_id, measured_at, readings = parse_packet(packet)
    if sensor_id not in REGISTERED_SENSORS:
        raise ValueError(f"Неизвестный источник данных — {sensor_id}.")

    greenhouse_id = REGISTERED_SENSORS[sensor_id]
    rows = []
    anomalies = []
    for indicator, value in readings.items():
        minimum, maximum = LIMITS[indicator]
        anomaly = not minimum <= value <= maximum
        rows.append((greenhouse_id, sensor_id, indicator, measured_at, value, anomaly))
        if anomaly:
            anomalies.append(indicator)

    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY,
                greenhouse_id INTEGER NOT NULL,
                sensor_id TEXT NOT NULL,
                indicator TEXT NOT NULL,
                measured_at TEXT NOT NULL,
                value REAL NOT NULL,
                anomaly INTEGER NOT NULL,
                UNIQUE(sensor_id, indicator, measured_at)
            )
        """)
        cursor = connection.executemany("""
            INSERT INTO readings (greenhouse_id, sensor_id, indicator, measured_at, value, anomaly)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(sensor_id, indicator, measured_at) DO NOTHING
        """, rows)
        return greenhouse_id, cursor.rowcount, anomalies


def main():
    parser = argparse.ArgumentParser(description="Приём JSON-пакета датчика из файла.")
    parser.add_argument("file", type=Path, help="Путь к JSON-файлу с пакетом.")
    args = parser.parse_args()
    logging.basicConfig(
        filename=MODULE_DIR / "sensor_events.log",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        with args.file.open(encoding="utf-8-sig") as source:
            packet = json.load(source)
        greenhouse_id, saved, anomalies = store_packet(packet)
    except (OSError, ValueError, sqlite3.Error) as error:
        logging.warning("Пакет отклонён. %s", error)
        print(f"Пакет отклонён. {error}", file=sys.stderr)
        return 1

    print(f"Теплица {greenhouse_id}. Сохранено показаний: {saved}.")
    if saved == 0:
        print("Пакет с этим временем уже обработан.")
    elif anomalies:
        fields = ", ".join(anomalies)
        print(f"Показания с пометкой «Аномалия»: {fields}.")
        logging.info("Теплица %s. Аномалия: %s.", greenhouse_id, fields)
    return 0


if __name__ == "__main__":
    sys.exit(main())
