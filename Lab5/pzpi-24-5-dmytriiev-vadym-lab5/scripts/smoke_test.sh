#!/usr/bin/env bash
# Basic smoke checks of a deployed Calure instance.
set -euo pipefail

BASE_URL="${CALURE_SERVER_URL:-http://127.0.0.1:8000}"
BASE_URL="${BASE_URL%/}"

echo "Checking ${BASE_URL}"
HEALTH="$(curl -fsS "${BASE_URL}/health")"
echo "  /health          $HEALTH"
ROOT_HTML="$(curl -fsS "${BASE_URL}/")"
echo "${ROOT_HTML}" | grep -q "Calure" || { echo "Web console not found" >&2; exit 1; }
echo "  /                web console OK"
curl -fsS -o /dev/null "${BASE_URL}/docs"
echo "  /docs            Swagger UI OK"
curl -fsS -o /dev/null "${BASE_URL}/openapi.json"
echo "  /openapi.json    OpenAPI OK"
echo "Smoke test: PASS"
