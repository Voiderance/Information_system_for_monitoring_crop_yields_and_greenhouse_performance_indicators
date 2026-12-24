"""Общее меню мониторинга теплицы."""

import json
from pathlib import Path
import sqlite3

from modules.module import main as manual
from modules.sensor_import import main as sensor
from modules.threshold_alerts import main as alerts


TITLE = "Уведомления теплицы"


def enter_manually():
    reading_id = manual.save_reading(
        input("Дата (ГГГГ-ММ-ДД): "),
        input("Номер теплицы: "),
        input("Показатель (temperature, humidity, illuminance, yield_kg): "),
        input("Значение: "),
    )
    print(f"Показание сохранено. Номер записи: {reading_id}.")


def load_packet():
    path = Path(input("Путь к JSON-файлу: ").strip().strip('"'))
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file)


def import_sensor_packet():
    greenhouse_id, saved, anomalies = sensor.store_packet(load_packet())
    print(f"Теплица {greenhouse_id}. Новых показаний: {saved}.")
    if anomalies:
        print("Аномалии: " + ", ".join(anomalies))


def main():
    actions = {
        "1": ("Ручной ввод показаний", enter_manually),
        "2": ("Загрузить пакет датчика", import_sensor_packet),
        "4": ("Повторить доставку уведомлений", retry_notifications),
    }

    while True:
        print(f"\n{TITLE}")
        for key, (label, _) in actions.items():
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
