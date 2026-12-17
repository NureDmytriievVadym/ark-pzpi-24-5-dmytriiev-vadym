# ЛР№2. Покрокова інструкція для відеозахисту

**Тема:** розробка бази даних для серверної частини Calure та REST API.
**Тривалість відео:** 7–9 хвилин. **Сценарій для читання:** `lab2-script.md`.

## 1. Що підготувати заздалегідь

1. Відкрити каталог лабораторної роботи:

   ```bash
   cd "ark-pzpi-24-5-dmytriiev-vadym/Lab2/pzpi-24-5-dmytriiev-vadym-lab2"
   ```

2. Переконатися, що встановлено Python 3.13, PostgreSQL 18 і залежності:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Створити окрему чисту базу даних для демонстрації (наприклад, `calure_lab2_demo`)
   і застосувати міграцію Alembic:

   ```bash
   createdb calure_lab2_demo
   export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_lab2_demo"
   export CALURE_SECRET_KEY="demo-secret-key-at-least-32-bytes-long"
   alembic upgrade head
   python scripts/seed_demo.py
   ```

   Якщо PostgreSQL не запущено як службу, його можна підняти в Docker:

   ```bash
   docker run -d --name calure-pg-lab2 -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:18
   ```

4. Запустити сервер в окремому вікні терміналу:

   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

5. Перевірити, що сервер відповідає:

   ```bash
   curl http://127.0.0.1:8000/health
   ```

6. Відкрити заздалегідь вкладки браузера:
   - `http://127.0.0.1:8000/docs` – Swagger UI;
   - `docs/report.md` або PDF звіту (для показу діаграм);
   - `app/models.py`, `alembic/versions/655654b35dcd_initial_schema.py`,
     `tests/test_api.py`;
   - термінал із активованим venv і змінними середовища.

## 2. Покроковий план запису

| Час | Що показати на екрані | Що сказати (за сценарієм) |
|---|---|---|
| 00:00–00:35 | Титульний кадр або перший слайд/вкладка з назвою ЛР2 | Вступ: тема, мета, стек, що буде продемонстровано |
| 00:35–01:20 | Рисунок архітектури зі звіту (`docs/diagrams/architecture.png`) та дерево каталогу `app/` | Призначення серверної частини, клієнти, FastAPI + SQLAlchemy + PostgreSQL + Alembic |
| 01:20–02:20 | Термінал: `psql ... \dt`, файл `app/models.py`, фрагмент міграції | 11 таблиць, 8 enum-типів, ключі, обмеження, індекси; команда `alembic upgrade head` |
| 02:20–03:30 | Swagger UI: `POST /api/v1/auth/login` (`vadym@calure.local / password123`), `GET /teams`, `POST /teams/{id}/tasks`, `POST /tasks/{id}/dependencies` | Взаємодія сервера з БД: ORM, транзакції, JWT-авторизація, створення задачі й залежності |
| 03:30–04:40 | Swagger UI: повторне додавання залежності або створення циклу (відповідь `409`), `GET /teams/{id}/tasks`, `GET /teams/{id}/time-sessions/summary` | Перевірка обмежень цілісності та бізнес-перевірок на рівні сервера; рольовий доступ |
| 04:40–05:50 | Swagger UI: `POST /teams/{id}/calendar/import`, `GET /teams/{id}/calendar.ics`, `POST /documents/{id}/extracted-fields`, `POST /extracted-fields/{id}/decision` | Робота з iCalendar та підтвердження витягнутих полів; перевірка відповідей API |
| 05:50–06:50 | Swagger UI: `GET /plans/{id}`, `POST /plans/{id}/approve` для нової версії, `GET /teams/{id}/audit`; або показати діаграми прецедентів/ER/БД | Планування, версіонування, аудит; UML-діаграма прецедентів, ER-діаграма, структура БД |
| 06:50–07:45 | Термінал: `pytest -v`, затем `python scripts/export_openapi.py` | Результат тестів `8 passed`, 30 шляхів OpenAPI; підсумок і подяка |

## 3. Корисні команди для демонстрації в терміналі

Отримати токен власника (використати у Swagger або curl):

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"vadym@calure.local","password":"password123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
```

Перевірити таблиці в PostgreSQL:

```bash
psql "$CALURE_DATABASE_URL" -c "\dt"
```

Вивести кількість таблиць і застосовану міграцію:

```bash
psql "$CALURE_DATABASE_URL" -tAc "select count(*) from information_schema.tables where table_schema='public' and table_name<>'alembic_version';"
alembic current
```

Запустити тести (для тесту потрібна окрема база `calure_test`):

```bash
createdb calure_test
CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_test" pytest -v
```

Перевірити кількість шляхів OpenAPI:

```bash
python3 -c "import json; print(len(json.load(open('docs/openapi.json'))['paths']))"
```

## 4. Що обов’язково показати у відео ЛР2

- Взаємодію серверної частини з БД: ORM-моделі, міграцію Alembic, реальний
  запис і читання даних у PostgreSQL, перевірку обмежень (цикл залежностей).
- Взаємодію серверної частини з клієнтом: Swagger UI або curl, JWT, коди
  відповідей `200/201/204/401/403/409/422`.
- Хронологічний опис у відео та в описі YouTube.

## 5. Готовий опис для YouTube

```text
Дмитрієв Вадим, ПЗПІ-24-5, ЛР№2 – Розробка бази даних і REST API Calure.

У відео демонструються будова серверної частини Calure, схема бази даних
PostgreSQL (11 таблиць, 8 перелічуваних типів), міграція Alembic, ORM-моделі
SQLAlchemy, робота REST API, перевірка обмежень цілісності, iCalendar,
підтвердження витягнутих полів, версіонування плану, аудит і результати
тестів (8 passed). Посилання на код: https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab2

00:00 Вступ і мета роботи
00:35 Архітектура та стек серверної частини
01:20 Схема бази даних і міграція Alembic
02:20 Взаємодія сервера з БД: задачі й залежності
03:30 Перевірка обмежень цілісності та ролей
04:40 iCalendar і підтвердження полів LLM
05:50 Плани, версіонування й аудит
06:50 Тести й OpenAPI, висновки

#Calure #FastAPI #PostgreSQL #SQLAlchemy #Refactoring #Programming
```

## 6. Чекліст після запису

- [ ] Переглянути відео: звук чистий, код і відповіді API читаються.
- [ ] Завантажити на YouTube з українською мовою відео та субтитрів.
- [ ] Вставити реальне посилання й таймкоди в Додаток А звіту ЛР2.
- [ ] Перегенерувати PDF/DOCX/TXT звіту, оновити GitHub, завантажити PDF на `dl.nure.ua`.
