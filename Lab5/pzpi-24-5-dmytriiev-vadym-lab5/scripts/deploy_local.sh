#!/usr/bin/env bash
# Local deployment of Calure without Docker: embedded PostgreSQL 18 cluster,
# Python venv, Alembic migrations, demo seed and Uvicorn (API + web console).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB5_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${LAB5_DIR}/../.." && pwd)"
APP_DIR="${REPO_ROOT}/Lab3/pzpi-24-5-dmytriiev-vadym-lab3"

RUNTIME_DIR="${CALURE_RUNTIME_DIR:-/tmp/calure_lab5_runtime}"
PGDATA="${RUNTIME_DIR}/pgdata"
LOGS_DIR="${RUNTIME_DIR}/logs"
BACKUP_DIR="${RUNTIME_DIR}/backups"
VENV_DIR="${RUNTIME_DIR}/venv"
PID_FILE="${RUNTIME_DIR}/uvicorn.pid"
ENV_FILE="${RUNTIME_DIR}/runtime.env"
PG_PORT="${CALURE_PG_PORT:-55435}"
API_PORT="${CALURE_PORT:-8000}"
SEED_DEMO="${CALURE_SEED_DEMO:-true}"

mkdir -p "${RUNTIME_DIR}" "${LOGS_DIR}" "${BACKUP_DIR}"

if ! command -v initdb >/dev/null 2>&1; then
    for candidate in /usr/lib/postgresql/*/bin; do
        if [ -x "${candidate}/initdb" ]; then
            export PATH="${candidate}:${PATH}"
            break
        fi
    done
fi
for tool in initdb pg_ctl psql createdb; do
    if ! command -v "${tool}" >/dev/null 2>&1; then
        echo "PostgreSQL tool '${tool}' not found. Install PostgreSQL 18 or set PATH." >&2
        exit 1
    fi
done

if [ ! -f "${ENV_FILE}" ]; then
    SECRET="${CALURE_SECRET_KEY:-$(openssl rand -hex 32)}"
    cat > "${ENV_FILE}" <<EOF
CALURE_SECRET_KEY=${SECRET}
CALURE_TOKEN_MINUTES=${CALURE_TOKEN_MINUTES:-1440}
CALURE_PASSWORD_ITERATIONS=${CALURE_PASSWORD_ITERATIONS:-210000}
EOF
    chmod 600 "${ENV_FILE}"
fi
# shellcheck disable=SC1090
source "${ENV_FILE}"

export CALURE_DATABASE_URL="postgresql+psycopg://postgres@/calure?host=/tmp&port=${PG_PORT}"
export CALURE_BACKUP_DIR="${CALURE_BACKUP_DIR:-${BACKUP_DIR}}"
export CALURE_CORS_ORIGINS="${CALURE_CORS_ORIGINS:-http://localhost:${API_PORT},http://127.0.0.1:${API_PORT}}"
if [ -f "${LAB5_DIR}/certs/server.crt" ]; then
    export CALURE_TLS_CERT_PATH="${CALURE_TLS_CERT_PATH:-${LAB5_DIR}/certs/server.crt}"
fi

if [ ! -d "${PGDATA}" ]; then
    echo "[deploy] init PostgreSQL cluster in ${PGDATA}"
    initdb -D "${PGDATA}" -U postgres --auth=trust --encoding=UTF8 --locale=C.UTF-8 \
        > "${LOGS_DIR}/initdb.log" 2>&1
fi

if ! pg_ctl -D "${PGDATA}" status >/dev/null 2>&1; then
    echo "[deploy] start PostgreSQL on port ${PG_PORT}"
    pg_ctl -D "${PGDATA}" \
        -o "-k /tmp -p ${PG_PORT} -c listen_addresses=''" \
        -l "${LOGS_DIR}/postgres.log" start >/dev/null
fi

if ! psql -h /tmp -p "${PG_PORT}" -U postgres -tAc \
    "SELECT 1 FROM pg_database WHERE datname='calure'" | grep -q 1; then
    createdb -h /tmp -p "${PG_PORT}" -U postgres calure
fi

if [ ! -x "${VENV_DIR}/bin/python" ]; then
    echo "[deploy] create virtual environment"
    python3 -m venv "${VENV_DIR}"
    "${VENV_DIR}/bin/pip" install -q --upgrade pip
fi
REQ_HASH="$(sha256sum "${APP_DIR}/requirements.txt" | awk '{print $1}')"
if [ ! -f "${VENV_DIR}/.requirements.sha256" ] || \
   [ "$(cat "${VENV_DIR}/.requirements.sha256")" != "${REQ_HASH}" ]; then
    echo "[deploy] install Python requirements"
    "${VENV_DIR}/bin/pip" install -q -r "${APP_DIR}/requirements.txt"
    echo "${REQ_HASH}" > "${VENV_DIR}/.requirements.sha256"
fi

if [ -f "${PID_FILE}" ]; then
    OLD_PID="$(cat "${PID_FILE}")"
    if kill -0 "${OLD_PID}" 2>/dev/null; then
        echo "[deploy] stop previous Uvicorn process ${OLD_PID}"
        kill "${OLD_PID}" 2>/dev/null || true
        for _ in $(seq 1 20); do
            kill -0 "${OLD_PID}" 2>/dev/null || break
            sleep 0.25
        done
    fi
    rm -f "${PID_FILE}"
fi

cd "${APP_DIR}"
echo "[deploy] apply Alembic migrations"
"${VENV_DIR}/bin/alembic" upgrade head > "${LOGS_DIR}/alembic.log" 2>&1
if [ "${SEED_DEMO}" = "true" ]; then
    "${VENV_DIR}/bin/python" scripts/seed_demo.py > "${LOGS_DIR}/seed.log" 2>&1 || true
fi

echo "[deploy] start Uvicorn on http://127.0.0.1:${API_PORT}"
nohup "${VENV_DIR}/bin/uvicorn" app.main:app \
    --host 0.0.0.0 --port "${API_PORT}" --proxy-headers \
    > "${LOGS_DIR}/api.log" 2>&1 &
echo $! > "${PID_FILE}"

for _ in $(seq 1 50); do
    if curl -fsS "http://127.0.0.1:${API_PORT}/health" >/dev/null 2>&1; then
        break
    fi
    sleep 0.2
done
if ! curl -fsS "http://127.0.0.1:${API_PORT}/health" >/dev/null 2>&1; then
    echo "API health check failed. See ${LOGS_DIR}/api.log" >&2
    exit 1
fi

echo "[deploy] Calure is running"
echo "  Web console / Swagger: http://127.0.0.1:${API_PORT}/  (docs: /docs)"
echo "  Health:                http://127.0.0.1:${API_PORT}/health"
echo "  Logs:                  ${LOGS_DIR}"
echo "  Runtime data:          ${RUNTIME_DIR}"
if [ "${SEED_DEMO}" = "true" ]; then
    echo "  Demo owner:            vadym@calure.local / password123"
    echo "  Demo member:           member@calure.local / password123"
fi
