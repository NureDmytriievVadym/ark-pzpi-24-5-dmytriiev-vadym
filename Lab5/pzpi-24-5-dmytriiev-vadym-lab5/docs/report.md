---
title: "з дисципліни “Аналіз та рефакторинг коду програмного забезпечення”\nна тему “Розгортання програмної системи Calure та демонстрація її роботи”"
report-type: "ЗВІТ ДО ЛАБОРАТОРНОЇ РОБОТИ №5"
ministry: "Міністерство освіти і науки України"
institution: "Харківський національний університет радіоелектроніки"
department: "Кафедра програмної інженерії"
student:
  label: "Виконав:"
  title: "студент гр. ПЗПІ-24-5"
  name: "Дмитрієв Вадим"
teacher:
  label: "Перевірив:"
  title: "ст. викладач кафедри ПІ"
  name: "Сокорчук Ігор Петрович"
city: "Харків"
year: "2026"
toc: true
numbering: section
bibliography: references.yaml
lang: uk-UA
---

# ВСТУП {-}

Мета роботи – розгорнути реалізовану програмну систему Calure (серверну частину з бізнес-логікою, адмініструванням і вебконсоллю та IoT-клієнт) у робочому середовищі, налаштувати її взаємодію з базою даних, TLS-проксі, резервним копіюванням і IoT-пристроєм та продемонструвати функціональність системи.

Завдання:

1. Розгорнути реалізовану програмну систему.
2. Перевірити та налаштувати роботу розгорнутої програмної системи.
3. Продемонструвати функціональність, описану в розділі 2.2 Vision & Scope.
4. Створити відеозапис демонстрації функціональності й підготувати хронологічний опис.
5. Створити звіт до лабораторної роботи та оновити репозиторій GitHub.

Система складається з трьох частин, реалізованих у попередніх лабораторних роботах: серверної частини FastAPI з PostgreSQL, вебконсолі та IoT-протоколу (лабораторні роботи №2–3), програмного забезпечення IoT-клієнта ESP32 і host-симулятора (лабораторна робота №4). У цій роботі виконано розгортання, налаштування TLS і резервного копіювання та наскрізну демонстрацію сценарію “команда → задачі й конфлікти → план → погодження → таймер ESP32 → план/факт → адміністрування”.

# АРХІТЕКТУРА ТА СКЛАД РОЗГОРТАННЯ

## Компоненти розгортання

Для розгортання підготовлено два взаємозамінні варіанти: контейнерний через Docker Compose [@compose] та локальний скрипт `deploy_local.sh` для середовища без Docker-демона. Обидва варіанти використовують той самий код застосунку `Lab3/pzpi-24-5-dmytriiev-vadym-lab3`, однакові міграції Alembic і ті самі змінні середовища. Склад контейнерного розгортання наведено на рисунку @fig:deployment, призначення компонентів – у таблиці @tbl:components.

![UML-діаграма розгортання програмної системи Calure](diagrams/deployment.png){#fig:deployment width=17cm}

: Компоненти розгортання {#tbl:components}

| Компонент | Технологія | Призначення |
|---|---|---|
| `db` | PostgreSQL 18 Alpine | Збереження даних, том `calure_pgdata`, healthcheck `pg_isready` |
| `api` | Python 3.13, FastAPI, Uvicorn | REST API `/api/v1`, протокол `/iot`, OpenAPI `/docs`, вебконсоль `/` |
| `nginx` (профіль `tls`) | Nginx 1.27 Alpine | TLS 1.2+ термінація, проксіювання на `api:8000`, порти 8080/8443 |
| `certs` | OpenSSL, самопідписаний сертифікат | `server.crt` і `server.key` для Nginx та контролю в адмінпанелі |
| `calure_backups` | Docker volume | JSON-резервні копії з SHA-256 та `pg_dump`-архіви |
| `entrypoint.sh` | Shell | `alembic upgrade head`, опційний `seed_demo.py`, запуск Uvicorn |
| `deploy_local.sh` | Bash, вбудований PostgreSQL 18, venv | Локальне розгортання без Docker із тим самим API та вебконсоллю |

## Змінні середовища та мережеві порти

Основні параметри розгортання винесено у змінні середовища (таблиця @tbl:env). Секрети не зберігаються в репозиторії: `.env.example` містить лише приклад, а `docker-compose.yml` вимагає явно задати `CALURE_SECRET_KEY` і використовує значення `POSTGRES_PASSWORD` із `.env`.

: Змінні середовища розгортання {#tbl:env}

| Змінна | Значення за замовчуванням / приклад | Призначення |
|---|---|---|
| `CALURE_DATABASE_URL` | `postgresql+psycopg://postgres:...@db:5432/calure` | Підключення SQLAlchemy до PostgreSQL |
| `CALURE_SECRET_KEY` | обов’язковий секрет ≥32 байт | Підпис JWT-токенів |
| `CALURE_TOKEN_MINUTES` | 1440 | Час дії токена користувача |
| `CALURE_BACKUP_DIR` | `/app/backups` або `/tmp/.../backups` | Каталог JSON-копій |
| `CALURE_SEED_DEMO` | `true` | Створення демонстраційних даних під час запуску |
| `CALURE_TLS_CERT_PATH` | `/certs/server.crt` | Сертифікат для `/admin/certificates` |
| `CALURE_CORS_ORIGINS` | `http://localhost:8000` | Дозволені джерела CORS |
| `POSTGRES_PASSWORD` | змінюється у `.env` | Пароль користувача `postgres` у контейнері БД |
| `CALURE_API_PORT` | 8000 | Зовнішній порт API й вебконсолі |
| `CALURE_HTTP_PORT`, `CALURE_HTTPS_PORT` | 8080, 8443 | Зовнішні порти Nginx (профіль `tls`) |

# НАЛАШТУВАННЯ ТА ЗАПУСК

## Контейнеризація та Docker Compose

Для серверної частини створено `Dockerfile` на базі `python:3.13-slim`: встановлюються залежності з `requirements.txt`, копіюється код застосунку, додається `curl` для healthcheck і запускається `scripts/entrypoint.sh`. Фрагмент точки входу наведено нижче.

```text
 1 #!/bin/sh
 2 set -eu
 3 alembic upgrade head
 4 if [ "${CALURE_SEED_DEMO:-false}" = "true" ]; then
 5     python scripts/seed_demo.py
 6 fi
 7 exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

`docker-compose.yml` описує сервіси `db` і `api`, тому `calure_pgdata` і `calure_backups`, залежність `api` від здорового стану `db` (`condition: service_healthy`), healthcheck контейнера `api` на `/health` і політику перезапуску `unless-stopped`. Сервіс `nginx` винесено в профіль `tls`, щоб звичайний запуск не вимагав наявності сертифікатів. Конфігурацію перевірено командою `docker compose config` (результат збережено в `docs/compose-config-check.txt`): синтаксис і підстановки змінних коректні. У середовищі виконання звіту Docker-демон не був запущений, тому фактичний запуск контейнерів не виконувався; розгортання й демонстрація проведені локальним скриптом на тому самому коді, тій самій схемі PostgreSQL 18 і тих самих міграціях.

## Локальне розгортання без Docker

Скрипт `scripts/deploy_local.sh` автоматизує повний цикл розгортання: ініціалізує кластер PostgreSQL 18 у `/tmp/calure_lab5_runtime/pgdata` (якщо його немає), запускає його на Unix-сокеті в `/tmp` із портом 55435, створює базу `calure`, формує Python venv і встановлює `requirements.txt`, застосовує `alembic upgrade head`, за потреби виконує `scripts/seed_demo.py`, запускає Uvicorn на порту 8000 у фоновому режимі з PID-файлом і чекає успішної відповіді `/health`. Секрет JWT генерується `openssl rand -hex 32` і зберігається в `runtime.env` із правами 600; якщо в проєкті є `certs/server.crt`, шлях до нього передається в `CALURE_TLS_CERT_PATH`. Скрипти `status_local.sh` і `stop_local.sh` показують стан та коректно зупиняють Uvicorn і PostgreSQL.

Фактичний запуск у середовищі виконання звіту завершився повідомленням `Calure is running`; перевірка `smoke_test.sh` підтвердила відповіді `/health` (`{"status":"ok","service":"Calure API"}`), вебконсолі `/`, Swagger UI `/docs` та `/openapi.json` (файл `docs/smoke-output.txt`). Для перевірки на іншому хості передбачено systemd-модуль `deploy/pzpi-24-5-dmytriiev-vadym-lab5.service` із `ExecStartPre` для міграцій та `EnvironmentFile` [@systemd].

## TLS і керування сертифікатами

Скрипт `generate_self_signed.sh` створює самопідписаний сертифікат `certs/server.crt` і ключ `certs/server.key` через OpenSSL [@openssl] із `CN=localhost` та SAN `DNS:localhost, IP:127.0.0.1`; ключ отримує права 600. Конфігурація `deploy/nginx.conf` піднімає HTTP на 80 (проксіювання) і HTTPS на 443 із TLS 1.2/1.3, HSTS і заголовками `X-Forwarded-*` [@nginx]. Адміністративний маршрут `GET /api/v1/admin/certificates` читає файл, вказаний у `CALURE_TLS_CERT_PATH`, і повертає суб’єкт, видавця, дату завершення та кількість днів до завершення; під час наскрізної перевірки отримано `configured=True items=1`. Для промислового середовища передбачено заміну самопідписаного сертифіката сертифікатом центру сертифікації та регулярне оновлення; закритий ключ у GitHub не потрапляє завдяки `.gitignore`.

## Резервне копіювання та відновлення

Передбачено два рівні резервного копіювання. На рівні застосунку маршрути суперадміністратора `/api/v1/admin/backups` створюють JSON-копію всіх 16 прикладних таблиць із контрольною сумою SHA-256, дозволяють завантажити файл, відновити його з підтвердженням `RESTORE` (із перевіркою формату та контрольної суми) та видалити. На рівні СУБД скрипт `backup_local.sh` виконує `pg_dump -Fc` у каталог резервних копій і зберігає `.sha256`; `restore_local.sh` перевіряє контрольну суму й відновлює дамп через `pg_restore --clean --if-exists`. Під час перевірки створено дамп `calure-pg-20261217-104845.dump` розміром 54 КБ (файл `docs/backup-output.txt`); відновлення JSON-копії перевірено в наскрізному тесті з відкатом тимчасово створеної задачі та зміни налаштувань.

# ДЕМОНСТРАЦІЯ ФУНКЦІОНАЛЬНОСТІ

## Наскрізний сценарій

Для відтворюваної демонстрації створено скрипт `scripts/e2e_demo.py`, який працює з розгорнутим сервером через HTTP API й керує host-симулятором ESP32 із лабораторної роботи №4. Сценарій охоплює сім етапів (таблиця @tbl:e2e): перевірку розгортання й вебконсолі, автентифікацію та RBAC, бізнес-логіку конфліктів/пріоритетів/плану, підтвердження витягнутого поля, адміністрування з резервною копією та відновленням, IoT-підключення й офлайн-сесію, локалізацію профілю. Усього виконано 67 перевірок `ok`, результат – `Deployment E2E RESULT: PASS`; повний вивід збережено в `docs/e2e-output.txt`.

: Етапи наскрізної демонстрації {#tbl:e2e}

| Етап | Перевірені функції | Результат |
|---|---|---|
| 1. Розгортання | `/health`, HTML вебконсолі, статика `app.js`, словники `uk/en`, OpenAPI (≥58 шляхів) | PASS |
| 2. Автентифікація | Вхід власника-суперадміністратора, профіль, команда, iCalendar, вхід учасника, заборона `/admin/stats` (403) | PASS |
| 3. Бізнес-логіка | Конфлікти (перевантаження, перетин, залежності), пріоритети, генерація плану v3, коментар, погодження, заміна попереднього плану | PASS |
| 4. LLM-поля | Отримання документів і полів, підтвердження поля зі статусом `confirmed` | PASS |
| 5. Адміністрування | Статистика, зміна налаштувань, JSON-копія, тимчасова задача, відкат відновленням, експорт, аудит, сертифікат | PASS |
| 6. IoT | Код підключення, `pair`, `sync pull`, зміна налаштувань на сервері, офлайн-таймер, 5 подій, `accepted=5`, тайм-сесія `esp32` (2 с) у план/факт | PASS |
| 7. Локалізація | Зміна `locale` профілю на `en` і повернення на `uk` | PASS |

Фрагмент виводу наскрізної перевірки наведено нижче.

```text
[5] Administration: settings, backup, restore, export, audit, certificates
  ok: admin statistics
  ok: backup created
  ok: backup restored
  ok: restore rolled back temporary task
  ok: restore rolled back settings
  ok: certificate status endpoint
  certificates: configured=True items=1

[6] IoT device pairing, settings sync and offline timer events
  ok: device settings delivered to device
  ok: timer_stopped event queued
  ok: offline push rejected by simulated network
  ok: events uploaded after reconnect
  ok: esp32 time session created
  esp32 session fbc96cf3-9caf-47a0-9b82-524c44e05afe duration=2s

Deployment E2E RESULT: PASS
  team=21b3765d-e38b-45bb-85a6-092cdb33f438
  plan v3 approved, comments tested
  backup=calure-backup-20261217-104837-18b08704.json restored successfully
  device=2cf2b37e-1659-4b9c-bfdd-8b572fe26e9f, esp32 session duration=2s
  audit entries shown=8
```

## Вебконсоль розгорнутої системи

Після виконання наскрізного сценарію вебконсоль розгорнутої системи перевірено у браузері Chromium: вхід власника, огляд, плани, пристрої та адміністрування; помилок JavaScript у консолі не зафіксовано. На рисунку @fig:dashboard наведено огляд із конфліктами, рейтингом пріоритету та план/факт; на рисунку @fig:devices – підключений ESP32-симулятор онлайн із налаштуваннями, отриманими від сервера; на рисунку @fig:admin – адміністрування з налаштуваннями, резервною копією, користувачами, аудитом і сертифікатом.

![Вебконсоль Calure: огляд конфліктів, пріоритетів і план/факт](screenshots/01_dashboard.png){#fig:dashboard width=16cm}

![Вебконсоль Calure: підключений ESP32-симулятор і налаштування пристрою](screenshots/03_devices.png){#fig:devices width=16cm}

![Вебконсоль Calure: адміністрування, резервні копії та сертифікат TLS](screenshots/04_admin.png){#fig:admin width=16cm}

## Відтворення демонстрації

Послідовність команд для повторення розгортання й демонстрації наведено нижче; вона використовується також у сценарії відеозахисту.

```bash
cd Lab5/pzpi-24-5-dmytriiev-vadym-lab5
./scripts/generate_self_signed.sh
./scripts/deploy_local.sh
./scripts/smoke_test.sh
/tmp/calure_lab5_runtime/venv/bin/python scripts/e2e_demo.py
./scripts/backup_local.sh
./scripts/status_local.sh
```

Вебконсоль відкривається за адресою `http://127.0.0.1:8000/`, облікові записи демонстраційних даних – `vadym@calure.local / password123` (власник, суперадміністратор) і `member@calure.local / password123` (учасник). Для контейнерного варіанта використовуються команди `docker compose up -d --build` та `docker compose --profile tls up -d --build` після налаштування `.env`.

# РЕЗУЛЬТАТИ ПЕРЕВІРКИ

Зведені результати перевірки наведено в таблиці @tbl:checks.

: Результати перевірки розгортання та системи {#tbl:checks}

| Перевірка | Команда / засіб | Результат |
|---|---|---|
| Синтаксис Docker Compose | `docker compose config` | Конфігурація валідна (код 0) |
| Локальне розгортання | `scripts/deploy_local.sh` | PostgreSQL 18.7, Uvicorn, міграції, seed – успішно |
| Smoke-перевірка | `scripts/smoke_test.sh` | `/health`, `/`, `/docs`, `/openapi.json` – PASS |
| Наскрізний сценарій | `scripts/e2e_demo.py` | 67 перевірок, `Deployment E2E RESULT: PASS` |
| Резервна копія БД | `scripts/backup_local.sh` | Дамп 54 КБ і SHA-256 створено |
| Інтеграційні тести сервера (ЛР3) | `pytest -v` | 15 passed |
| Модульні тести IoT-ядра (ЛР4) | `make test` | 131/131 checks passed |
| Вебконсоль | Chromium (Playwright), вхід і розділи | Помилок JavaScript немає |

Окремо слід зазначити, що контейнерний запуск Docker у середовищі виконання звіту не виконувався через відсутність запущеного Docker-демона; перевірено конфігурацію Compose, Dockerfile і точку входу, а працездатність того самого застосунку, міграцій і протоколів підтверджено локальним розгортанням і наскрізним тестом. Для відеозахисту передбачено демонстрацію локального розгортання (перевірено) та, за наявності Docker, аналогічний запуск через `docker compose` із профілем `tls`.

# ВИСНОВКИ {-}

У лабораторній роботі №5 програмну систему Calure розгорнуто у двох варіантах: контейнерному (PostgreSQL 18, FastAPI/Uvicorn, Nginx із профілем TLS, томи даних і резервних копій, healthcheck, міграції та seed у точці входу) і локальному (вбудований кластер PostgreSQL 18, Python venv, Alembic, Uvicorn, TLS-сертифікат, скрипти керування). Налаштовано резервне копіювання на рівні застосунку (JSON + SHA-256, відновлення з перевіркою) і СУБД (`pg_dump`/`pg_restore`), контроль TLS-сертифіката, резервне проксіювання Nginx. Наскрізною перевіркою з 67 успішними кроками продемонстровано ключові функції системи: автентифікацію й RBAC, виявлення конфліктів і пріоритетів, генерацію та погодження плану, підтвердження LLM-полів, адміністрування з відкатом даних, підключення IoT-клієнта, офлайн-сесію таймера й облік план/факт, а також українську й англійську локалізації вебконсолі.

# ПЕРЕЛІК ДЖЕРЕЛ ПОСИЛАННЯ {-}

::: {#refs}
:::

# ДОДАТОК А. Відеозапис {.appendix}

Відеозапис демонстрації розгорнутої системи буде додано після його створення та завантаження на YouTube. Після запису потрібно вставити реальне посилання та хронологічний опис із таймкодами; сценарій запису наведено в окремому файлі `video-defense/lab5-script.md`.

# ДОДАТОК Б. Посилання на програмний код {.appendix}

Матеріали лабораторної роботи розміщено в репозиторії GitHub у каталозі `Lab5/pzpi-24-5-dmytriiev-vadym-lab5`: <https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab5/pzpi-24-5-dmytriiev-vadym-lab5>.

- `docker-compose.yml`, `.env.example` – конфігурація контейнерного розгортання;
- `deploy/nginx.conf` – TLS reverse proxy;
- `deploy/pzpi-24-5-dmytriiev-vadym-lab5.service` – приклад systemd-модуля;
- `scripts/deploy_local.sh`, `stop_local.sh`, `status_local.sh` – локальне розгортання;
- `scripts/generate_self_signed.sh` – генерація TLS-сертифіката;
- `scripts/backup_local.sh`, `restore_local.sh` – резервне копіювання PostgreSQL;
- `scripts/smoke_test.sh`, `e2e_demo.py` – перевірка й наскрізна демонстрація;
- `docs/report.md`, `docs/diagrams/`, `docs/screenshots/`, `docs/*-output.txt` – звіт, діаграма, скріншоти й результати.

Код серверної частини та IoT-клієнта, які розгортаються: `Lab3/pzpi-24-5-dmytriiev-vadym-lab3` (у ньому також `Dockerfile` і `scripts/entrypoint.sh`) та `Lab4/pzpi-24-5-dmytriiev-vadym-lab4`.
