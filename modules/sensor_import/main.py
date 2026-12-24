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


def import_readings(packet):
    sensor_id, measured_at, readings = parse_packet(packet)
    if sensor_id not in REGISTERED_SENSORS:
        raise ValueError(f"Неизвестный источник данных — {sensor_id}.")

    greenhouse_id = REGISTERED_SENSORS[sensor_id]
    saved = 0
    result = []
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        connection.row_factory = sqlite3.Row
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
        for indicator, value in readings.items():
            minimum, maximum = LIMITS[indicator]
            cursor = connection.execute("""
                INSERT INTO readings (greenhouse_id, sensor_id, indicator, measured_at, value, anomaly)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(sensor_id, indicator, measured_at) DO NOTHING
            """, (greenhouse_id, sensor_id, indicator, measured_at, value, not minimum <= value <= maximum))
            saved += cursor.rowcount
            row = connection.execute("""
                SELECT greenhouse_id, sensor_id, indicator, measured_at, value, anomaly
                FROM readings WHERE sensor_id = ? AND indicator = ? AND measured_at = ?
            """, (sensor_id, indicator, measured_at)).fetchone()
            result.append(dict(row))

    return greenhouse_id, saved, result


def store_packet(packet):
    greenhouse_id, saved, readings = import_readings(packet)
    anomalies = [reading["indicator"] for reading in readings if reading["anomaly"]]
    return greenhouse_id, saved, anomalies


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
