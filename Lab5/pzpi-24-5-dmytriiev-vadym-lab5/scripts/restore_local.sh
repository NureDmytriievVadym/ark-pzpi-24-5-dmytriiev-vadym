#!/usr/bin/env bash
# Restore a PostgreSQL custom-format dump created by backup_local.sh.
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: $0 <path-to-.dump>" >&2
    exit 2
fi
DUMP="$1"
RUNTIME_DIR="${CALURE_RUNTIME_DIR:-/tmp/calure_lab5_runtime}"
PG_PORT="${CALURE_PG_PORT:-55435}"
PGDATA="${RUNTIME_DIR}/pgdata"

if [ -f "${DUMP}.sha256" ]; then
    sha256sum -c "${DUMP}.sha256"
fi
if [ -d "${PGDATA}" ] && pg_ctl -D "${PGDATA}" status >/dev/null 2>&1; then
    echo "Stopping API briefly before restore is recommended."
fi
pg_restore -h /tmp -p "${PG_PORT}" -U postgres -d calure --clean --if-exists "${DUMP}"
echo "Restored ${DUMP}"
