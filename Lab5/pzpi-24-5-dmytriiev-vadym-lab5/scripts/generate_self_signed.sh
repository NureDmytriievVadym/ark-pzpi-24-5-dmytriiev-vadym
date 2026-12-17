#!/usr/bin/env bash
# Generate a self-signed TLS certificate for the local nginx/HTTPS demo.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB5_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
CERT_DIR="${LAB5_DIR}/certs"
mkdir -p "${CERT_DIR}"

openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout "${CERT_DIR}/server.key" \
    -out "${CERT_DIR}/server.crt" \
    -days "${CALURE_CERT_DAYS:-365}" \
    -subj "/CN=localhost/O=Calure Demo" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"

chmod 600 "${CERT_DIR}/server.key"
echo "Certificate written to ${CERT_DIR}/server.crt"
openssl x509 -in "${CERT_DIR}/server.crt" -noout -subject -dates
