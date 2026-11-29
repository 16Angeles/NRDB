#!/usr/bin/env python3

import base64
import getpass
import json
import os
import secrets
import ssl
import urllib.error
import urllib.request
from pathlib import Path

lab_dir = Path(__file__).resolve().parent.parent
password_file = lab_dir / ".env.dashboards"
ca_file = lab_dir / "certs" / "root-ca.pem"

if password_file.exists():
    raise SystemExit(
        "Файл .env.dashboards уже существует. "
        "Пароль не изменён."
    )

admin_password = getpass.getpass("Пароль администратора OpenSearch: ")
dashboard_password = secrets.token_urlsafe(24)

credentials = base64.b64encode(
    f"admin:{admin_password}".encode()
).decode()

request = urllib.request.Request(
    "https://localhost:9200/_plugins/_security/api/internalusers/kibanaserver",
    data=json.dumps({
        "password": dashboard_password,
        "description": "Служебный пользователь OpenSearch Dashboards"
    }).encode(),
    headers={
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/json",
    },
    method="PUT",
)

context = ssl.create_default_context(cafile=str(ca_file))

try:
    with urllib.request.urlopen(request, context=context) as response:
        result = response.read().decode()
except urllib.error.HTTPError as error:
    print(f"Ошибка OpenSearch: HTTP {error.code}")
    print(error.read().decode())
    raise SystemExit(1)

fd = os.open(password_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as file:
    file.write(f"DASHBOARDS_PASSWORD={dashboard_password}\n")

print("Пользователь kibanaserver настроен.")
print("Пароль сохранён в .env.dashboards; не добавляйте файл в Git.")