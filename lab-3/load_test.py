#!/usr/bin/env python3
"""Send concurrent requests with the same fresh client ID."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from uuid import uuid4
import argparse
import time

parser = argparse.ArgumentParser(description='Load-test the rate limiter')
parser.add_argument('--requests', type=int, default=100)
parser.add_argument('--workers', type=int, default=10)
args = parser.parse_args()
if args.requests < 1 or args.workers < 1:
    parser.error('requests and workers must be positive')
client_id = 'load-' + uuid4().hex

def send(_):
    req = Request('http://127.0.0.1:8000/api', headers={'X-Client-ID': client_id})
    try:
        with urlopen(req, timeout=10) as response:
            return str(response.status)
    except HTTPError as e:
        return str(e.code)
    except (URLError, TimeoutError) as e:
        return 'connection_error'

start = time.monotonic()
with ThreadPoolExecutor(max_workers=args.workers) as pool:
    result = Counter(pool.map(send, range(args.requests)))
duration = time.monotonic() - start
print(f'Клиент: {client_id}')
print(f'Запросов: {args.requests}; потоков: {args.workers}; время: {duration:.2f} с')
for status, count in sorted(result.items()):
    print(f'HTTP {status}: {count}')
print(f'Средняя интенсивность: {args.requests / duration:.1f} запросов/с')
if sum(result.get(k,0) for k in result if k not in ('200','429')):
    raise SystemExit('Тест завершён с ошибками, проверьте сервис')
