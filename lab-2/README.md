# Лабораторная работа №2. Эксплуатация OpenSearch 3.8

## Цель работы

Развернуть защищённый кластер OpenSearch с Hot-Warm архитектурой,
настроить управление жизненным циклом логов и подключить мониторинг.

## Ход работы

### 1. Развёртывание

## Кластер OpenSearch

Развёрнут учебный кластер OpenSearch 3.8 из двух узлов:

- `opensearch-hot` — управляющий узел и узел для новых данных;
- `opensearch-warm` — узел для warm-данных.

Для транспортного соединения между узлами и REST API настроен
TLS. Инициализация безопасности выполняется скриптом
[`init-security.sh`](scripts/init-security.sh).

Проверка узлов и их атрибутов:


![Узлы кластера OpenSearch](screenshots/02-cluster.png)

## OpenSearch Dashboards

OpenSearch Dashboards развёрнут через Docker Compose и подключён
к кластеру по HTTPS.

Адрес интерфейса: http://localhost:5601

![OpenSearch Dashboards](screenshots/03-dashboards.png)

### 2. Ролевая модель

## Роли и пользователи

В OpenSearch созданы роли:

| Роль | Назначение | Пользователь |
| --- | --- | --- |
| `logs_writer` | Запись в data stream `logs` | `writer_user` |
| `logs_reader` | Чтение `logs*` | `reader_user` |
| `metrics_monitor` | Получение метрик кластера и узлов | `monitor_user` |

Пользователи и привязки ролей создаются скриптом
[`create-users.py`](scripts/create-users.py).
Пароли вводятся при запуске скрипта и не хранятся в репозитории.

![Создание пользователей и назначение ролей](screenshots/04-users-and-roles.png)

### 3. Управление индексами

## Логи nginx

Для генерации логов развёрнут nginx с тестовой страницей.
Журнал обращений настроен в формате JSON:

- страница: http://localhost:8080;
- конфигурация: [nginx.conf](nginx/nginx.conf);
- файл журнала: `/var/log/nginx/access-json.log`.

## Шаблон и data stream

Для логов создан шаблон [logs-template.json](templates/logs-template.json)
и data stream `logs`. Новые индексы размещаются на hot-узле.

## Передача логов

nginx записывает обращения в JSON. Fluent Bit читает журнал и
отправляет записи в data stream `logs` по HTTPS.

![Логи nginx в OpenSearch](screenshots/05-nginx-logs.png)


### Политика хранения

Настроена [ISM-политика](templates/logs-policy.json):

- rollover при размере индекса 1 МБ **или** возрасте 1 минута;
- перенос старого индекса на warm-узел после rollover;
- удаление индекса после достижения возраста 10 минут.

Интервал проверки ISM установлен на одну минуту. Поскольку
проверка выполняется периодически, действия могут происходить
позже заданного порога.

При проверке подтвердился rollover по возрасту: индекс
`.ds-logs-000002` создал следующий индекс `.ds-logs-000003`.

![Проверка rollover](screenshots/06-rollover-policy.png)

Условие rollover по размеру и автоматическое применение политики
к новым индексам ещё требуют отдельной проверки.

### 4. Мониторинг

На узлы OpenSearch установлен плагин Prometheus Exporter 3.8.0.0.
Доступ к метрикам проверен под пользователем `monitor_user`:

![Проверка плагина Prometheus](screenshots/07-prometheus-plugin.png)

Prometheus собирает метрики с обоих узлов OpenSearch.
Для визуализации создан дашборд Grafana со следующими панелями:

- доступность узлов;
- количество узлов кластера;
- использование памяти JVM;
- поисковые запросы в секунду.

![Дашборд мониторинга OpenSearch](screenshots/09-grafana-dashboard.png)