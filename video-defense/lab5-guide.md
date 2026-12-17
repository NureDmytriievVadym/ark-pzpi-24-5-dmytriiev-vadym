# ЛР№5. Покрокова інструкція для відеозахисту

**Тема:** розгортання програмної системи Calure та демонстрація її роботи.
**Тривалість відео:** 7–9 хвилин. **Сценарій для читання:** `lab5-script.md`.

## 1. Підготовка розгортання

### Варіант А. Локальне розгортання (перевірено, рекомендується для запису)

Потрібно: Python 3.13, PostgreSQL 18 (команди `initdb`, `pg_ctl`, `psql`,
`createdb`), `curl`, `openssl`, компілятор `g++` і `make` для симулятора IoT.
Порт 8000 має бути вільним (зупиніть інші запущені сервери Calure).

```bash
cd "ark-pzpi-24-5-dmytriiev-vadym/Lab5/pzpi-24-5-dmytriiev-vadym-lab5"
./scripts/generate_self_signed.sh
./scripts/stop_local.sh 2>/dev/null || true
rm -rf /tmp/calure_lab5_runtime
./scripts/deploy_local.sh
./scripts/smoke_test.sh
```

Скрипт створить кластер PostgreSQL 18 у `/tmp/calure_lab5_runtime/pgdata`,
застосує міграції Alembic, створить демонстраційні дані й запустить Uvicorn на
`http://127.0.0.1:8000`. Перевірка `smoke_test.sh` має завершитися `Smoke test: PASS`.

### Варіант Б. Docker Compose (якщо Docker-демон запущено)

```bash
cd "ark-pzpi-24-5-dmytriiev-vadym/Lab5/pzpi-24-5-dmytriiev-vadym-lab5"
./scripts/generate_self_signed.sh
cp .env.example .env
# у .env задати надійні POSTGRES_PASSWORD і CALURE_SECRET_KEY
docker compose up -d --build
docker compose --profile tls up -d --build
curl http://127.0.0.1:8000/health
```

Не стверджуйте у відео, що контейнери запускалися, якщо ви обрали варіант А.
Для варіанта А можна показати валідацію конфігурації:
`POSTGRES_PASSWORD=test CALURE_SECRET_KEY=test-secret-key-at-least-32-bytes docker compose config >/dev/null && echo OK`.

### Підготовка вікон

Відкрити заздалегідь:
- браузер: `http://127.0.0.1:8000/` (вкладки “Огляд”, “Плани”, “Документи”,
  “Пристрої”, “Час”, “Адміністрування”);
- термінал 1: каталог `Lab5/pzpi-24-5-dmytriiev-vadym-lab5`, запущений стек;
- термінал 2: каталог `Lab4/pzpi-24-5-dmytriiev-vadym-lab4` для симулятора;
- файли `docker-compose.yml`, `scripts/deploy_local.sh`, рисунок
  `docs/diagrams/deployment.png`.

## 2. Покроковий план запису

| Час | Дія на екрані | Коментар за сценарієм |
|---|---|---|
| 00:00–00:35 | Титульний кадр, далі відкрита вебконсоль Calure | Вступ, мета, склад системи (сервер ЛР2–3, IoT ЛР4) |
| 00:35–01:25 | Рисунок `docs/diagrams/deployment.png`, файли `docker-compose.yml`, `Dockerfile`, `scripts/deploy_local.sh` | Архітектура розгортання: PostgreSQL 18, api, nginx TLS, томи, healthcheck; локальний варіант |
| 01:25–02:05 | Термінал: `./scripts/deploy_local.sh`, `./scripts/smoke_test.sh` | Міграції Alembic, демонстраційні дані, перевірка `/health`, вебконсолі й OpenAPI |
| 02:05–03:05 | Браузер: вхід `vadym@calure.local / password123`, вкладка “Огляд” | Бізнес-логіка: конфлікти (перевантаження, залежності), рейтинг пріоритетів, план/факт |
| 03:05–04:00 | “Плани”: згенерувати чернетку, додати коментар, погодити; “Документи”: підтвердити поле | Генерація плану, версіонування, людина підтверджує витягнуте поле |
| 04:00–05:00 | “Адміністрування”: змінити `daily_capacity_minutes`, створити резервну копію, показати список, аудит, сертифікат TLS | Адміністрування, JSON-копія з SHA-256, відновлення/експорт/імпорт, аудит |
| 05:00–07:00 | “Пристрої” → створити код; термінал 2: симулятор `pair`, `sync pull`, `select 1`, `net off`, `timer start/pause/resume/stop`, `sync push` (помилка), `net on`, `sync push`; у браузері “Пристрої” і “Час” | Налаштування IoT-клієнта, офлайн-режим, взаємодія IoT-клієнта із сервером, тайм-сесія ESP32 |
| 07:00–07:50 | Термінал: `python scripts/e2e_demo.py`, `./scripts/backup_local.sh`; перемикач мови EN/UK у вебконсолі | 67 перевірок `ok`, `Deployment E2E RESULT: PASS`, резервний дамп, локалізація, висновки |

## 3. Команди для IoT-демонстрації в ЛР5

Після натискання “Згенерувати код” у розділі “Пристрої” скопіювати код, потім
у терміналі 2:

```bash
cd "ark-pzpi-24-5-dmytriiev-vadym/Lab4/pzpi-24-5-dmytriiev-vadym-lab4"
make simulator
export CALURE_SERVER_URL="http://127.0.0.1:8000"
export CALURE_IOT_HOME="/tmp/calure_lab5_iot"
rm -rf "$CALURE_IOT_HOME"
./build/calure_iot_sim
```

Команди в симуляторі:

```text
pair ВАШ_КОД "ESP32 Lab5" esp32-lab5-demo
sync pull
tasks
select 1
net off
timer start
# 2–3 секунди
timer pause
# 1 секунда
timer resume
# 2 секунди
timer stop
events
sync push
net on
sync push
events
```

Після `net on` і `sync push` побачите `accepted=5 duplicate=0 rejected=0`.
Оновіть сторінку “Пристрої” та перейдіть на “Час” – з’явиться сесія ESP32.
Якщо ця сама пара `email/password` вже використовувалася в іншій демонстрації,
переконайтеся, що база очищена командою `rm -rf /tmp/calure_lab5_runtime` перед
`deploy_local.sh`, інакше дані можуть містити попередні пристрої.

## 4. Наскрізна перевірка й резервне копіювання

```bash
cd "ark-pzpi-24-5-dmytriiev-vadym/Lab5/pzpi-24-5-dmytriiev-vadym-lab5"
/tmp/calure_lab5_runtime/venv/bin/python scripts/e2e_demo.py
./scripts/backup_local.sh
./scripts/status_local.sh
```

Очікувано: `Deployment E2E RESULT: PASS`, 67 рядків `ok`, повідомлення про
збережений дамп `calure-pg-....dump` та статус запущених сервісів. Скрипт
перевірки використовує симулятор із `Lab4`; його буде зібрано автоматично,
якщо бінарника ще немає.

## 5. Готовий опис для YouTube

```text
Дмитрієв Вадим, ПЗПІ-24-5, ЛР№5 – Розгортання програмної системи Calure та демонстрація її роботи.

У відео показано архітектуру розгортання Calure (PostgreSQL 18, FastAPI/Uvicorn,
Nginx TLS, томи резервних копій, Alembic, healthcheck, локальний скрипт
deploy_local.sh), перевірку smoke-тестом і наскрізний сценарій: конфлікти й
пріоритети, генерація та погодження плану, підтвердження LLM-поля, налаштування
й резервна копія з відновленням, аудит, сертифікат TLS, підключення ESP32-
симулятора, офлайн-таймер і синхронізація подій, тайм-сесія ESP32 у план/факт.
Наскрізна перевірка: 67 перевірок, PASS. Посилання на код:
https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab5

00:00 Вступ і мета роботи
00:35 Архітектура розгортання
01:25 Запуск і smoke-перевірка
02:05 Огляд бізнес-логіки у вебконсолі
03:05 Плани, коментарі, погодження, LLM-поля
04:00 Адміністрування, резервні копії, аудит і сертифікат
05:00 Налаштування IoT-клієнта та підключення
05:50 Офлайн-таймер і синхронізація з сервером
06:30 Перевірка сесії ESP32 у вебконсолі
07:00 Наскрізний тест, резервний дамп, локалізація
07:40 Висновки

#Calure #Deployment #Docker #FastAPI #PostgreSQL #IoT #Refactoring
```

## 6. Чекліст після запису

- [ ] У відео показано реальний запуск системи й перевірку `/health`.
- [ ] Продемонстровано бізнес-логіку, адміністрування, налаштування IoT і взаємодію IoT із сервером.
- [ ] Відео завантажено на YouTube з українською мовою відео та субтитрів.
- [ ] Реальне посилання й таймкоди вставлено в Додаток А звіту ЛР5, PDF оновлено й завантажено на `dl.nure.ua`.
