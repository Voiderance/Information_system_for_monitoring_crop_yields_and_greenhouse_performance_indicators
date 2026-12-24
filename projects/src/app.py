"""Общее меню мониторинга теплицы."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3

from modules.module import main as manual
from modules.sensor_import import main as sensor
from modules.threshold_alerts import main as alerts


TITLE = "Мониторинг теплицы"


def enter_manually():
    reading_id = manual.save_reading(
        input("Дата (ГГГГ-ММ-ДД): "),
        input("Номер теплицы: "),
        input("Показатель (temperature, humidity, illuminance, yield_kg): "),
        input("Значение: "),
    )
    print(f"Показание сохранено. Номер записи: {reading_id}.")


def show_manual_readings():
    if not manual.DATABASE.exists():
        print("Ручных показаний пока нет.")
        return

    with closing(sqlite3.connect(manual.DATABASE)) as connection:
        rows = connection.execute("""
            SELECT id, greenhouse_id, indicator, measured_at, value
            FROM readings
            WHERE source = 'manual'
            ORDER BY id DESC
            LIMIT 10
        """).fetchall()
    if not rows:
        print("Ручных показаний пока нет.")
    for reading_id, greenhouse_id, indicator, measured_at, value in rows:
        print(f"№ {reading_id} | теплица {greenhouse_id} | {measured_at[:10]} | {indicator}: {value:g}")


def load_packet():
    path = Path(input("Путь к JSON-файлу: ").strip().strip('"'))
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file)


def import_sensor_packet():
    greenhouse_id, saved, readings = sensor.import_readings(load_packet())
    print(f"Теплица {greenhouse_id}. Новых показаний: {saved}.")
    for reading in readings:
        bounds = sensor.LIMITS[reading["indicator"]]
        message = alerts.check_sensor_reading(reading, *bounds)
        if message:
            print(message)


def main():
    actions = {
        "1": ("Ручной ввод показаний", enter_manually),
        "3": ("Последние ручные показания", show_manual_readings),
        "2": ("Загрузить пакет датчика", import_sensor_packet),
        "4": ("Повторить доставку уведомлений", retry_notifications),
    }

    while True:
        print(f"\n{TITLE}")
        for key, (label, _) in sorted(actions.items()):
            print(f"{key}. {label}")
        print("0. Выход")

        try:
            choice = input("Выберите действие: ").strip()
            if choice == "0":
                return
            action = actions.get(choice)
            if action is None:
                print("Введите номер действия из меню.")
                continue
            action[1]()
        except (OSError, ValueError, sqlite3.Error) as error:
            print(f"Ошибка: {error}")
        except (EOFError, KeyboardInterrupt):
            print()
            return


def retry_notifications():
    print(alerts.run_operation(alerts.retry_delivery))


if __name__ == "__main__":
    main()
