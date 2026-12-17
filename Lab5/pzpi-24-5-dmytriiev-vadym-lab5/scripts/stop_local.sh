#!/usr/bin/env bash
# Stop local Uvicorn and embedded PostgreSQL started by deploy_local.sh.
set -euo pipefail

RUNTIME_DIR="${CALURE_RUNTIME_DIR:-/tmp/calure_lab5_runtime}"
PGDATA="${RUNTIME_DIR}/pgdata"
PID_FILE="${RUNTIME_DIR}/uvicorn.pid"

if [ -f "${PID_FILE}" ]; then
    PID="$(cat "${PID_FILE}")"
    if kill -0 "${PID}" 2>/dev/null; then
        echo "Stopping Uvicorn pid ${PID}"
        kill "${PID}" 2>/dev/null || true
        for _ in $(seq 1 20); do
            kill -0 "${PID}" 2>/dev/null || break
            sleep 0.25
        done
    fi
    rm -f "${PID_FILE}"
fi

if [ -d "${PGDATA}" ] && pg_ctl -D "${PGDATA}" status >/dev/null 2>&1; then
    echo "Stopping PostgreSQL cluster ${PGDATA}"
    pg_ctl -D "${PGDATA}" stop -m fast >/dev/null
fi
echo "Calure local deployment stopped."
