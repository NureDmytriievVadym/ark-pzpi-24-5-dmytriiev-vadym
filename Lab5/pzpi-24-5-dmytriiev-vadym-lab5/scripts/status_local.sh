#!/usr/bin/env bash
# Check local deployment health, PostgreSQL and logs.
set -euo pipefail

RUNTIME_DIR="${CALURE_RUNTIME_DIR:-/tmp/calure_lab5_runtime}"
PGDATA="${RUNTIME_DIR}/pgdata"
API_PORT="${CALURE_PORT:-8000}"

echo "API health:"
if curl -fsS "http://127.0.0.1:${API_PORT}/health"; then
    echo
else
    echo "  NOT RESPONDING"
fi
if [ -d "${PGDATA}" ] && pg_ctl -D "${PGDATA}" status >/dev/null 2>&1; then
    echo "PostgreSQL: running (${PGDATA})"
else
    echo "PostgreSQL: stopped"
fi
if [ -f "${RUNTIME_DIR}/uvicorn.pid" ] && kill -0 "$(cat "${RUNTIME_DIR}/uvicorn.pid")" 2>/dev/null; then
    echo "Uvicorn pid: $(cat "${RUNTIME_DIR}/uvicorn.pid")"
else
    echo "Uvicorn: not running"
fi
