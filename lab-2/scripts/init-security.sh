#!/usr/bin/env bash
set -euo pipefail
umask 077

LAB_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$LAB_DIR"

CONTAINER="$(docker compose ps -q opensearch-hot)"

if [ -z "$CONTAINER" ]; then
  echo "Ошибка: контейнер opensearch-hot не найден."
  exit 1
fi

TEMP_DIR="$(mktemp -d "$LAB_DIR/certs/security-init.XXXXXX")"
REMOTE_DIR="/tmp/lab2-security-init-$$"

cleanup() {
  rm -rf "$TEMP_DIR"
  docker exec --user 0 "$CONTAINER" \
    rm -rf "$REMOTE_DIR" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "Придумайте пароль администратора OpenSearch."
echo "Используйте не менее 8 символов, буквы разных регистров,"
echo "цифры и специальный символ."
read -r -s -p "Пароль: " ADMIN_PASSWORD
echo

if [ -z "$ADMIN_PASSWORD" ]; then
  echo "Ошибка: пароль не может быть пустым."
  exit 1
fi

echo "Создаём хеш пароля..."
HASH="$(
  printf '%s\n' "$ADMIN_PASSWORD" |
    docker exec -i "$CONTAINER" bash -c '
      IFS= read -r password
      exec /usr/share/opensearch/plugins/opensearch-security/tools/hash.sh -p "$password"
    ' | grep '^\$2' | tail -1
)"
unset ADMIN_PASSWORD

if [ -z "$HASH" ]; then
  echo "Ошибка: не удалось получить хеш пароля."
  exit 1
fi

echo "Подготавливаем конфигурацию безопасности..."
mkdir -p "$TEMP_DIR/config"

docker cp \
  "$CONTAINER:/usr/share/opensearch/config/opensearch-security/." \
  "$TEMP_DIR/config/"


cat > "$TEMP_DIR/config/internal_users.yml" <<EOF
_meta:
  type: "internalusers"
  config_version: 2

admin:
  hash: "$HASH"
  reserved: true
  backend_roles:
    - "admin"
  description: "Администратор учебного кластера"
EOF

unset HASH

cp certs/admin.pem "$TEMP_DIR/admin.pem"
cp certs/admin.key "$TEMP_DIR/admin.key"

docker exec --user 0 "$CONTAINER" mkdir -p "$REMOTE_DIR"
docker cp "$TEMP_DIR/." "$CONTAINER:$REMOTE_DIR/"

echo "Инициализируем Security-плагин..."
docker exec --user 0 "$CONTAINER" \
  /usr/share/opensearch/plugins/opensearch-security/tools/securityadmin.sh \
  -cd "$REMOTE_DIR/config" \
  -icl -nhnv \
  -cacert /usr/share/opensearch/config/certs/root-ca.pem \
  -cert "$REMOTE_DIR/admin.pem" \
  -key "$REMOTE_DIR/admin.key" \
  -h localhost \
  -p 9200

echo "Настройка безопасности применена."