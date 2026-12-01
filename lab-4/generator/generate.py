#!/usr/bin/env python3
import base64
import datetime
import json
import os
import random
import time
import urllib.parse
import urllib.request
import uuid

URL = os.environ['CLICKHOUSE_URL']
user = os.environ['CLICKHOUSE_USER']
password = os.environ['CLICKHOUSE_PASSWORD']
auth = base64.b64encode(f'{user}:{password}'.encode()).decode()
categories = ['electronics', 'clothes', 'home', 'books']

def send(rows):
    query = urllib.parse.urlencode({'query': 'INSERT INTO shop.orders FORMAT JSONEachRow'})
    body = '\n'.join(json.dumps(row) for row in rows).encode()
    req = urllib.request.Request(URL + '?' + query, data=body,
        headers={'Authorization': 'Basic ' + auth, 'Content-Type': 'application/x-ndjson'}, method='POST')
    with urllib.request.urlopen(req, timeout=15) as response:
        response.read()

def generate(n, historical=False):
    now = datetime.datetime.now(datetime.timezone.utc)
    return [{'order_id': str(uuid.uuid4()),
             'event_time': (now - datetime.timedelta(seconds=random.randint(0, 86390) if historical else 0)).strftime('%Y-%m-%d %H:%M:%S'),
             'category': random.choice(categories),
             'amount': f'{random.randint(500, 300000) / 100:.2f}'} for _ in range(n)]

print('Создание первой партии и запуск генератора...', flush=True)
first = generate(500, historical=True)
while True:
    try:
        send(first)
        print('Загружена первая партия: 500 заказов за последние 24 часа.', flush=True)
        break
    except Exception as exc:
        print(f'ClickHouse ещё не готов: {exc}; повтор через 5 секунд', flush=True)
        time.sleep(5)
while True:
    time.sleep(10)
    try:
        send(generate(5))
        print('Добавлено 5 заказов.', flush=True)
    except Exception as exc:
        print(f'Ошибка загрузки партии: {exc}', flush=True)
