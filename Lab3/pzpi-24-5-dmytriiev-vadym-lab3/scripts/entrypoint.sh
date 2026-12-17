#!/bin/sh
set -eu

alembic upgrade head

if [ "${CALURE_SEED_DEMO:-false}" = "true" ]; then
    python scripts/seed_demo.py
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
