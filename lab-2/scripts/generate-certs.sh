#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CERT_DIR="$LAB_DIR/certs"

mkdir -p "$CERT_DIR"

if [ -e "$CERT_DIR/root-ca.key" ]; then
  echo "Сертификаты уже существуют в $CERT_DIR."
  echo "Существующие ключи не изменены."
  exit 1
fi

umask 077

echo "Создаём учебный центр сертификации..."
openssl genrsa -out "$CERT_DIR/root-ca.key" 2048

openssl req -new -x509 -sha256 \
  -key "$CERT_DIR/root-ca.key" \
  -out "$CERT_DIR/root-ca.pem" \
  -days 365 \
  -subj "/O=NRDB/OU=Lab/CN=NRDB Lab CA"

create_node_cert() {
  local name="$1"
  local ext_file="$CERT_DIR/${name}.ext"

  openssl genrsa -out "$CERT_DIR/${name}.key" 2048

  openssl req -new \
    -key "$CERT_DIR/${name}.key" \
    -out "$CERT_DIR/${name}.csr" \
    -subj "/O=NRDB/OU=Lab/CN=${name}"

  cat > "$ext_file" <<EOF
basicConstraints=CA:FALSE
keyUsage=digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth,clientAuth
subjectAltName=DNS:${name},DNS:localhost,IP:127.0.0.1
EOF

  openssl x509 -req -sha256 \
    -in "$CERT_DIR/${name}.csr" \
    -CA "$CERT_DIR/root-ca.pem" \
    -CAkey "$CERT_DIR/root-ca.key" \
    -CAcreateserial \
    -out "$CERT_DIR/${name}.pem" \
    -days 365 \
    -extfile "$ext_file"

  rm "$CERT_DIR/${name}.csr" "$ext_file"
}

echo "Создаём сертификаты узлов..."
create_node_cert opensearch-hot
create_node_cert opensearch-warm

echo "Создаём сертификат администратора..."
openssl genrsa -out "$CERT_DIR/admin.key" 2048

openssl req -new \
  -key "$CERT_DIR/admin.key" \
  -out "$CERT_DIR/admin.csr" \
  -subj "/O=NRDB/OU=Lab/CN=admin"

cat > "$CERT_DIR/admin.ext" <<'EOF'
basicConstraints=CA:FALSE
keyUsage=digitalSignature,keyEncipherment
extendedKeyUsage=clientAuth
EOF

openssl x509 -req -sha256 \
  -in "$CERT_DIR/admin.csr" \
  -CA "$CERT_DIR/root-ca.pem" \
  -CAkey "$CERT_DIR/root-ca.key" \
  -CAcreateserial \
  -out "$CERT_DIR/admin.pem" \
  -days 365 \
  -extfile "$CERT_DIR/admin.ext"

rm "$CERT_DIR/admin.csr" "$CERT_DIR/admin.ext"

echo "Готово. Сертификаты созданы в $CERT_DIR"
echo "Не добавляйте приватные ключи в Git."