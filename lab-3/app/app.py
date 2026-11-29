import os
import re
import time

import redis
from flask import Flask, Response, jsonify, request
from prometheus_client import Counter, Histogram, CONTENT_TYPE_LATEST, generate_latest

app = Flask(__name__)
redis_client = redis.Redis.from_url(os.environ.get('REDIS_URL', 'redis://redis:6379/0'), socket_connect_timeout=2, socket_timeout=2, decode_responses=True)
LIMIT = int(os.environ.get('RATE_LIMIT', '10'))
WINDOW = int(os.environ.get('RATE_WINDOW_SECONDS', '60'))
if LIMIT < 1 or WINDOW < 1:
    raise ValueError('RATE_LIMIT and RATE_WINDOW_SECONDS must be positive')

requests_total = Counter('rate_limiter_requests_total', 'Rate limiter requests by outcome', ['outcome'])
request_duration = Histogram('rate_limiter_request_duration_seconds', 'Duration of rate-limited API requests')
redis_errors = Counter('rate_limiter_redis_errors_total', 'Redis errors in the rate limiter')

SCRIPT = '''
local count = redis.call('INCR', KEYS[1])
local ttl = redis.call('TTL', KEYS[1])
if count == 1 or ttl < 0 then
  redis.call('EXPIRE', KEYS[1], tonumber(ARGV[1]))
  ttl = tonumber(ARGV[1])
end
return {count, ttl}
'''

@app.get('/')
def home():
    return jsonify(service='redis-rate-limiter', message='GET /api; X-Client-ID optional', limit=LIMIT, window_seconds=WINDOW)

@app.get('/api')
def api():
    start = time.monotonic()
    try:
        client = request.headers.get('X-Client-ID', request.remote_addr or 'unknown')
        if not re.fullmatch(r'[A-Za-z0-9._:-]{1,80}', client):
            requests_total.labels('invalid').inc()
            return jsonify(error='invalid client id'), 400
        try:
            count, ttl = redis_client.eval(SCRIPT, 1, 'rate_limit:' + client, WINDOW)
        except redis.RedisError:
            redis_errors.inc()
            requests_total.labels('error').inc()
            return jsonify(error='Redis unavailable; requests are rejected'), 503
        if count > LIMIT:
            requests_total.labels('blocked').inc()
            response = jsonify(error='rate limit exceeded', limit=LIMIT, retry_after_seconds=ttl)
            response.status_code = 429
            response.headers['Retry-After'] = str(max(0, ttl))
            return response
        requests_total.labels('allowed').inc()
        return jsonify(message='request accepted', count=count, limit=LIMIT, remaining=max(0, LIMIT-count), window_remaining_seconds=ttl)
    finally:
        request_duration.observe(time.monotonic() - start)

@app.get('/metrics')
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)

@app.get('/health')
def health():
    try:
        redis_client.ping()
        return jsonify(status='ok')
    except redis.RedisError:
        return jsonify(status='redis_unavailable'), 503
