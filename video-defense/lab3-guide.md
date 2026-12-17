# ЛР№3. Покрокова інструкція для відеозахисту

**Тема:** бізнес-логіка та функції адміністрування серверної частини Calure.
**Тривалість відео:** 7–9 хвилин. **Сценарій для читання:** `lab3-script.md`.

## 1. Підготовка чистого середовища

1. Відкрити каталог:

   ```bash
   cd "ark-pzpi-24-5-dmytriiev-vadym/Lab3/pzpi-24-5-dmytriiev-vadym-lab3"
   ```

2. Створити venv і встановити залежності:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Створити чисту базу, застосувати другу міграцію та створити демонстраційні дані:

   ```bash
   createdb calure_lab3_demo
   export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_lab3_demo"
   export CALURE_SECRET_KEY="demo-secret-key-at-least-32-bytes-long"
   export CALURE_BACKUP_DIR="/tmp/calure_lab3_demo_backups"
   alembic upgrade head
   python scripts/seed_demo.py
   ```

4. Запустити сервер (порт 8000 має бути вільним):

   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

5. Відкрити у браузері:
   - вебконсоль `http://127.0.0.1:8000/`;
   - Swagger UI `http://127.0.0.1:8000/docs`;
   - файли `app/services/conflicts.py`, `app/services/admin.py`,
     `app/services/devices.py`, рисунок `docs/diagrams/activity.png`,
     рисунок `docs/diagrams/sequence.png`.

## 2. Покроковий план запису

| Час | Дія на екрані | Коментар за сценарієм |
|---|---|---|
| 00:00–00:35 | Титульний кадр / вкладка зі звітом | Вступ, мета, що показано |
| 00:35–01:10 | Рисунок діяльності/архітектури, дерево `app/services/` | Розширення ЛР2: 6 нових таблиць (усього 17), 58 шляхів OpenAPI, нові сервіси й вебконсоль |
| 01:10–02:30 | Вебконсоль: вхід власником, огляд; Swagger `GET /teams/{id}/conflicts` | 6 типів конфліктів, рівні важливості, пропозиції; `auto_applied=false`; перевантаження 360 хв при нормі 240 |
| 02:30–03:20 | Swagger `GET /teams/{id}/priority` або панель пріоритетів | Формула оцінки 0–100, ваги, терміновість, глибина залежностей, статус |
| 03:20–04:35 | Вебконсоль: “Плани” → згенерувати чернетку, показати позиції; Swagger: коментар, погодження; показати рисунок `sequence.png` | Топологічне сортування, розподіл за днями й денною ємністю, версія плану, заміна попереднього, коментарі, аудит; UML-діаграма взаємодії |
| 04:35–05:55 | Вебконсоль “Адміністрування”: статистика, зміна `daily_capacity_minutes`, створення копії, перегляд файлу; Swagger `GET /admin/audit`, `GET /admin/certificates` | Роль суперадміністратора, захист останнього адміністратора, JSON-копія з SHA-256, відновлення, експорт/імпорт, аудит, сертифікат |
| 05:55–07:15 | Вебконсоль “Пристрої” → створити код; термінал: `curl` `POST /iot/pair`, потім двічі `POST /iot/events` з тим самим `client_event_id`; Swagger `GET /teams/{id}/time-sessions` | IoT-протокол: одноразовий код, хеш токена, ідемпотентність, `accepted` і `duplicate`, тайм-сесія `esp32` |
| 07:15–08:05 | Термінал: `pytest -v`, `alembic current`, підрахунок таблиц/шляхів | 15 тестів пройдено, 17 таблиць, 58 шляхів OpenAPI |
| 08:05–08:40 | Рисунки діяльності й взаємодії або вкладка звіту | Висновки, подяка |

## 3. Команди для IoT-демонстрації

Після створення коду в розділі “Пристрої” вебконсолі (кнопка
“Згенерувати код”) виконати в терміналі (замінити `CODE` на код із екрана):

```bash
PAIR=$(curl -s -X POST http://127.0.0.1:8000/api/v1/iot/pair \
  -H "Content-Type: application/json" \
  -d '{"pairing_code":"CODE","name":"ESP32 Demo","serial_number":"esp32-demo-001","firmware_version":"1.0.0"}')
echo "$PAIR" | python3 -m json.tool
DEVICE_TOKEN=$(echo "$PAIR" | python3 -c "import sys,json; print(json.load(sys.stdin)['device_token'])")
```

Створити подію та навмисно надіслати її двічі (ідемпотентність):

```bash
TASK_ID=$(curl -s http://127.0.0.1:8000/api/v1/iot/tasks \
  -H "Authorization: Bearer $DEVICE_TOKEN" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['tasks'][0]['id'])")
NOW=$(date -u +%Y-%m-%dT%H:%M:%SZ)
START=$(date -u -d '2 minutes ago' +%Y-%m-%dT%H:%M:%SZ)
BODY="{\"events\":[{\"client_event_id\":\"demo-stop-1\",\"event_type\":\"timer_stopped\",\"task_id\":\"$TASK_ID\",\"occurred_at\":\"$NOW\",\"payload\":{\"started_at\":\"$START\",\"ended_at\":\"$NOW\",\"duration_seconds\":120}}]}"
curl -s -X POST http://127.0.0.1:8000/api/v1/iot/events \
  -H "Authorization: Bearer $DEVICE_TOKEN" -H "Content-Type: application/json" \
  -d "$BODY" | python3 -m json.tool
# Повторити той самий запит – у відповіді буде "duplicate"
curl -s -X POST http://127.0.0.1:8000/api/v1/iot/events \
  -H "Authorization: Bearer $DEVICE_TOKEN" -H "Content-Type: application/json" \
  -d "$BODY" | python3 -m json.tool
```

На macOS замінити `date -u -d '2 minutes ago'` на
`date -u -v-2M` або вказати будь-які коректні UTC-мітки вручну.

## 4. Тести й перевірка

```bash
createdb calure_lab3_test
CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_lab3_test" \
CALURE_BACKUP_DIR="/tmp/calure_lab3_test_backups" pytest -v
psql "$CALURE_DATABASE_URL" -tAc "select count(*) from information_schema.tables where table_schema='public' and table_name<>'alembic_version';"
alembic current
python3 -c "import json; print(len(json.load(open('docs/openapi.json'))['paths']))"
```

Очікувано: `15 passed`, 17 таблиць, ревізія `4607ef8e4538`, 58 шляхів.

## 5. Готовий опис для YouTube

```text
Дмитрієв Вадим, ПЗПІ-24-5, ЛР№3 – Бізнес-логіка та адміністрування серверної частини Calure.

Демонстрація виявлення конфліктів планування, оцінювання пріоритетів задач,
генерації чернетки плану з урахуванням залежностей і денної ємності, аналітики
план/факт, коментарів і погодження плану. Показано функції суперадміністратора:
користувачі, налаштування системи, резервні копії JSON із SHA-256, відновлення,
експорт та імпорт, аудит, сертифікати TLS. Окремо продемонстровано IoT-протокол:
код підключення, видача токена, ідемпотентна обробка подій таймера й створення
тайм-сесії ESP32. Результат тестів: 15 passed. Посилання на код:
https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab3

00:00 Вступ і мета роботи
00:35 Розширення архітектури та схеми БД
01:10 Конфлікти планування
02:30 Оцінювання пріоритету задач
03:20 Генерація, коментарі та погодження плану
04:35 Адміністрування, резервні копії й аудит
05:55 IoT-протокол та ідемпотентність подій
07:15 Інтеграційні тести й OpenAPI
08:05 Висновки

#Calure #FastAPI #Refactoring #CleanCode #IoT #PostgreSQL
```

## 6. Чекліст після запису

- [ ] У кадрі видно і конфлікти, і генерацію плану, і адміністрування, і IoT-відповіді.
- [ ] Відео завантажено на YouTube з українською мовою відео та субтитрів.
- [ ] Реальне посилання й таймкоди вставлено в Додаток А звіту ЛР3.
- [ ] PDF звіту оновлено й завантажено на `dl.nure.ua`, TXT оновлено на GitHub.
