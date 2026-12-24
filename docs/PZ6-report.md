# ПЗ 6. Интеграция модулей мониторинга теплицы

[Репозиторий проекта](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators) и интеграционная ветка [`integration/pz6`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/integration/pz6).

## Цель

Собрать модули ПЗ 5 в одно консольное приложение, связать импорт показаний с уведомлениями и отработать объединение параллельных изменений в Git.

## Объединение модулей ПЗ 5

Интеграционная ветка создана от `main` [`6ad2c53`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/6ad2c53d6baa565381166bb6be45550e13aaa817). После каждого слияния запускался новый модуль. При добавлении следующего проверялась доступность ранее объединённых модулей.

| Шаг | Ветка и исходный коммит | Слияние | Результат проверки |
|---|---|---|---|
| 1 | [`Dudov`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/Dudov) [`10e9186`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/10e91866f170a14d46bbb6e6e6800039ec2c8157) | [`16d086f`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/16d086fbfe8141b00d50af51e6d6c3f204bd99dd) | Ручной ввод влажности 65 сохранил запись № 1 в SQLite. |
| 2 | [`Khromilin`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/Khromilin) [`15552d9`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/15552d9c3135810b6aaafa5c2475109c32ba76b8) | [`2fd6dc6`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/2fd6dc62341c64a04f0fcf68e21ba8d92b361095) | Пример JSON сохранил три показания. Команда ручного модуля осталась доступна. |
| 3 | [`Bahramov`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/Bahramov) [`ad67bd3`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/ad67bd355942eb1b2a101464276dd33c02d20472) | [`b5b2479`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/b5b247946c8f02f8a452ba9a03f4c1367608ebf3) | Показание 51 °C создало уведомление. Повторный запуск импорта распознал ранее обработанный пакет. Команда ручного модуля осталась доступна. |

## Общее приложение

Из корня репозитория запустите `python -m projects.src.app`. Для проверки использовался Python 3.12.14.

Общий файл [projects/src/app.py](../projects/src/app.py) вызывает самостоятельные модули. При импорте пакет JSON сохраняется в SQLite. Программа передаёт ID теплицы и датчика, тип показателя, время в UTC и числовое значение в проверку порогов. Повторный импорт использует сохранённые значения, а повторная обработка той же временной метки не создаёт дубликат уведомления. Доставка демонстрируется локально.

## Ветки общего файла

Все три тематические ветки созданы от базового коммита [`71a55a2`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/71a55a26fa746c6bdcfe674eeb969db8bd0b089b).

| Роль | Ветка | Изменение в общем файле | Коммит |
|---|---|---|---|
| Дудов | [`integration/dudov-menu`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/integration/dudov-menu) | Просмотр последних ручных показаний | [`12e4359`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/12e43595503759d59b0f6e3a1a892fefb3ecb79c) |
| Хромилин | [`integration/khromilin-menu`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/integration/khromilin-menu) | Передача показаний датчика в модуль уведомлений | [`a33647c`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/a33647c37f957f71e3cf270e530d818b1a65882e) |
| Бахрамов | [`integration/bahramov-menu`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/tree/integration/bahramov-menu) | Повторная доставка уведомлений из очереди | [`9ee4d89`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/9ee4d89026321ac5f333ec0a076679da1ff7ac8f) |

В таблице указано распределение функций по ролям. Три правки опубликованы с одной учётной записи, поэтому эти коммиты подтверждают наличие отдельных веток и изменений общего файла. Индивидуальный вклад каждого участника по критерию личных коммитов предстоит подтвердить собственными правками.

## Конфликт и разрешение

После слияния ветки ручных показаний [`f0ce895`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/f0ce895ca1cbbe17763da08306b9e0204d4b677e) и ветки импорта [`bad1331`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/bad13311371da6ed4f06703b5f4e5d8e994dac15) слияние ветки уведомлений остановилось в `projects/src/app.py`. В двух ветках по-разному изменили одну строку `TITLE` от общей базы. Ниже фрагмент, полученный в локальной копии актуальных веток при выполнении `git merge`.

> ```text
> <<<<<<< HEAD
> TITLE = "Показания теплицы"
> =======
> TITLE = "Уведомления теплицы"
> >>>>>>> integration/bahramov-menu
> ```

Согласованный заголовок — `TITLE = "Мониторинг теплицы"`. В итоговом файле сохранены обработчик импорта и повторная доставка из очереди. Исправление зафиксировано в merge-коммите [`03c08bb`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/03c08bb34bc94fdbeaafe5460d1b46b95574b2bf).

## Фактические проверки итоговой сборки

| Проверка | Результат |
|---|---|
| Запуск | Открылось меню, доступны четыре действия и выход. |
| Ручной ввод и просмотр | Влажность 65 сохранена и появилась в списке. |
| Загрузка пакета с 51 °C | Сохранены три показания. Для температуры выше порога 50 °C создано уведомление № 1. |
| Повтор того же пакета | Сохранено ноль новых показаний, второго уведомления нет. |
| Отсутствующий файл и текст вместо числа | Показаны ошибки. После них просмотр ручных записей по-прежнему работает. |
| Очередь при недоступном канале | Уведомление № 2 осталось в очереди. Пункт 4 доставил его в демонстрационном режиме. Повторный вызов показал пустую очередь. |

Проверенный коммит общего кода — [`03c08bb`](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commit/03c08bb34bc94fdbeaafe5460d1b46b95574b2bf). Историю можно открыть в [графе коммитов интеграционной ветки](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/commits/integration/pz6) или посмотреть локально командой `git log --oneline --graph --decorate --all`.

[Сравнение сборки с main](https://github.com/Voiderance/Information_system_for_monitoring_crop_yields_and_greenhouse_performance_indicators/compare/main...integration/pz6).
