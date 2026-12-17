#!/usr/bin/env bash
# Create a PostgreSQL custom-format dump of the deployed database.
set -euo pipefail

RUNTIME_DIR="${CALURE_RUNTIME_DIR:-/tmp/calure_lab5_runtime}"
BACKUP_DIR="${CALURE_BACKUP_DIR:-${RUNTIME_DIR}/backups}"
PG_PORT="${CALURE_PG_PORT:-55435}"
STAMP="$(date -u +%Y%m%d-%H%M%S)"
TARGET="${BACKUP_DIR}/calure-pg-${STAMP}.dump"
mkdir -p "${BACKUP_DIR}"

pg_dump -h /tmp -p "${PG_PORT}" -U postgres -d calure -Fc -f "${TARGET}"
sha256sum "${TARGET}" > "${TARGET}.sha256"
ls -lh "${TARGET}"
echo "Dump saved: ${TARGET}"
