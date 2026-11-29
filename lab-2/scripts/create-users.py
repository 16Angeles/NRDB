#!/usr/bin/env python3

import base64
import getpass
import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path

lab_dir = Path(__file__).resolve().parent.parent
ca_file = lab_dir / "certs" / "root-ca.pem"
context = ssl.create_default_context(cafile=str(ca_file))

admin_password = getpass.getpass("Пароль администратора OpenSearch: ")

auth = base64.b64encode(
    f"admin:{admin_password}".encode()
).decode()

users = [
    ("writer_user", "logs_writer"),
    ("reader_user", "logs_reader"),
    ("monitor_user", "metrics_monitor"),
]


def put(path, payload):
    request = urllib.request.Request(
        f"https://localhost:9200{path}",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
        },
        method="PUT",
    )

    try:
        with urllib.request.urlopen(request, context=context) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        print(f"Ошибка HTTP {error.code}: {error.read().decode()}")
        raise SystemExit(1)


for username, role in users:
    password = getpass.getpass(f"Придумайте пароль для {username}: ")

    if not password:
        raise SystemExit("Пустой пароль недопустим.")

    # Отдельная backend-роль связывает пользователя с ролью OpenSearch.
    backend_role = f"lab_{role}"

    put(
        f"/_plugins/_security/api/internalusers/{username}",
        {
            "password": password,
            "backend_roles": [backend_role],
        },
    )

    put(
        f"/_plugins/_security/api/rolesmapping/{role}",
        {
            "backend_roles": [backend_role],
            "users": [],
            "hosts": [],
        },
    )

    print(f"Готово: {username} → {role}")

print("Все пользователи созданы, роли назначены.")