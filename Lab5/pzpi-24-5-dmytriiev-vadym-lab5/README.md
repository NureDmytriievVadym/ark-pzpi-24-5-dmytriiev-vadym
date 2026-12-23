# Calure deployment (Lab 5)

Розгортання програмної системи Calure (серверна частина лабораторної роботи №2–3,
вебконсоль, взаємодія з IoT-клієнтом лабораторної роботи №4) і наскрізна
демонстрація її роботи.

## Склад

- `docker-compose.yml` – контейнери `db` (PostgreSQL 18), `api` (FastAPI/Uvicorn +
  вебконсоль із `Lab3/.../app/web`) та профіль `tls` з `nginx` (TLS 1.2+).
- `.env.example` – приклад змінних середовища (секрети, порти, прапорці).
- `deploy/nginx.conf` – reverse proxy з HTTP і HTTPS.
- `deploy/pzpi-24-5-dmytriiev-vadym-lab5.service` – приклад systemd-модуля для
  розгортання без Docker.
- `scripts/deploy_local.sh` – локальне розгортання без Docker: вбудований
  кластер PostgreSQL 18 у `/tmp/calure_lab5_runtime`, Python venv, міграції
  Alembic, демонстраційні дані, Uvicorn на порту 8000. Скрипт перевірено в
  середовищі виконання звіту (PostgreSQL 18.7, Python 3.13).
- `scripts/stop_local.sh`, `scripts/status_local.sh` – керування локальним стендом.
- `scripts/generate_self_signed.sh` – самопідписаний TLS-сертифікат для `certs/`.
- `scripts/smoke_test.sh` – перевірка `/health`, `/`, `/docs`, `/openapi.json`.
- `scripts/backup_local.sh`, `scripts/restore_local.sh` – резервна копія й
  відновлення PostgreSQL (`pg_dump`/`pg_restore` + SHA-256).
- `scripts/e2e_demo.py` – наскрізний сценарій демонстрації з використанням
  сервера та host-симулятора ESP32 з `Lab4`.
- `docs/` – звіт, діаграма розгортання, скріншоти вебконсолі, результати
  перевірок (`smoke-output.txt`, `e2e-output.txt`, `backup-output.txt`,
  `compose-config-check.txt`, `compose-up-output.txt`).

## Розгортання через Docker Compose

```bash
cd Lab5/pzpi-24-5-dmytriiev-vadym-lab5
cp .env.example .env
# Відредагуйте .env: задайте надійні POSTGRES_PASSWORD і CALURE_SECRET_KEY
docker compose up -d --build
curl http://127.0.0.1:8000/health
```

Вебконсоль: <http://127.0.0.1:8000/>, Swagger UI: <http://127.0.0.1:8000/docs>.
Демонстраційні дані створюються, якщо `CALURE_SEED_DEMO=true`:
`vadym@calure.local / password123` (власник, суперадміністратор) і
`member@calure.local / password123` (учасник).

Для PostgreSQL 18 том `calure_pgdata` монтується в `/var/lib/postgresql`
(бо каталог `PGDATA` у цих образах – `/var/lib/postgresql/18/docker`).
Стан контейнерів і перевірка: `docker compose ps`, `./scripts/smoke_test.sh`.
Результат перевіреного запуску збережено в `docs/compose-up-output.txt`.

На системах із SELinux bind-монти `certs` і `deploy/nginx.conf` мають опцію
`:z` (`:ro,z`). Без неї контейнер отримує
`PermissionError: [Errno 13] Permission denied: '/certs/server.crt'`
(HTTP 500 у вкладці адміністрування) і nginx не може прочитати
`/etc/nginx/conf.d/default.conf`.

### Зміна `POSTGRES_PASSWORD` на вже створеному томі

Офіційний образ PostgreSQL застосовує `POSTGRES_PASSWORD` лише під час
першої ініціалізації порожнього тому. Якщо змінити пароль у `.env` після
першого запуску, API отримає `password authentication failed for user
"postgres"`. Варіанти виправлення:

```bash
# 1) зберегти дані: оновити пароль ролі в контейнері й перезапустити API
docker compose exec db psql -U postgres -d calure \
  -c "ALTER USER postgres WITH PASSWORD '<новий-пароль>';"
docker compose restart api

# 2) або скинути дані й ініціалізувати том заново
docker compose down -v
docker compose up -d --build
```

Пароль підставляється в `CALURE_DATABASE_URL`, тому використовуйте
URL-безпечні символи (літери, цифри, `-`, `_`) або екрануйте їх.

Профіль TLS із Nginx:

```bash
./scripts/generate_self_signed.sh
docker compose --profile tls up -d --build
# HTTPS: https://127.0.0.1:8443/ (самопідписаний сертифікат)
```

У `Lab3/pzpi-24-5-dmytriiev-vadym-lab3/Dockerfile` збірка образу запускає
`scripts/entrypoint.sh`: `alembic upgrade head`, за потреби `seed_demo.py`, далі
`uvicorn app.main:app --host 0.0.0.0 --port 8000`. Для контейнера `api` задано
healthcheck на `/health`.

## Локальне розгортання без Docker

```bash
cd Lab5/pzpi-24-5-dmytriiev-vadym-lab5
./scripts/generate_self_signed.sh   # необов'язково, для /admin/certificates
./scripts/deploy_local.sh
./scripts/smoke_test.sh
./scripts/status_local.sh
```

Зупинка: `./scripts/stop_local.sh`. Дані, логи та віртуальне середовище
зберігаються в `/tmp/calure_lab5_runtime` (можна змінити `CALURE_RUNTIME_DIR`).
Локальний стенд використовує PostgreSQL на порту 55435 (Unix-сокет `/tmp`) і
Uvicorn на порту 8000; порти змінюються змінними `CALURE_PG_PORT` і `CALURE_PORT`.

## Перевірка та демонстрація

```bash
./scripts/smoke_test.sh
/tmp/calure_lab5_runtime/venv/bin/python scripts/e2e_demo.py
./scripts/backup_local.sh
```

`e2e_demo.py` перевіряє: доступність вебконсолі й OpenAPI; вхід власника й
заборону адміністративного маршруту для учасника; конфлікти, пріоритети,
генерацію, коментування й погодження плану; підтвердження витягнутого поля;
налаштування системи, резервну копію, відновлення з відкатом змін, експорт,
аудит і сертифікат; підключення симулятора ESP32, синхронізацію налаштувань,
офлайн-сесію та її відправку (`accepted=5`), створення тайм-сесії `esp32` і
відображення в план/факт; зміну локалізації профілю. Очікуваний результат:
`Deployment E2E RESULT: PASS`.

Приклад перевірки конфігурації Compose без запущеного Docker-демона:

```bash
POSTGRES_PASSWORD=test CALURE_SECRET_KEY=test-secret-key-at-least-32-bytes \
    docker compose config >/dev/null && echo OK
```
