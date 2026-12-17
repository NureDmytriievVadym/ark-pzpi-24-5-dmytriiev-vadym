# Calure server (Lab 3)

Серверна частина Calure для лабораторної роботи №3: повний попередній функціонал
лабораторної роботи №2 (PostgreSQL, SQLAlchemy, Alembic, FastAPI, JWT/RBAC) та
нові бізнес-функції, засоби адміністрування, IoT-протокол і вебконсоль.

## Нове в лабораторній роботі №3

- **Бізнес-логіка**:
  - виявлення конфліктів планування (перетин дедлайнів, перевантаження виконавців,
    порушення залежностей, прострочення, пріоритетні задачі без виконавця);
  - розрахунок пріоритету задач за формулою з вагою пріоритету, терміновістю,
    глибиною залежностей і статусом;
  - детермінований генератор чернетки плану з урахуванням залежностей, робочих
    днів, денної ємності та часового поясу `Europe/Kyiv`;
  - аналітика план/факт за задачами, виконавцями та тижнями;
  - коментарі до версій плану й погодження/відхилення.
- **Адміністрування**:
  - роль суперадміністратора (`is_superuser`), керування користувачами,
    деактивація, анонімізація персональних даних;
  - налаштування системи (`system_settings`) і журнал системних дій;
  - резервні копії JSON із контрольною сумою SHA-256, завантаження, відновлення
    та видалення; експорт/імпорт даних через API;
  - статистика системи, аудит, перевірка сертифікатів TLS;
  - експорт персональних даних і видалення власного акаунта.
- **IoT-протокол**:
  - коди підключення пристрою та одноразова видача токена;
  - налаштування ESP32 (яскравість, робочий інтервал, перерва, мова, часовий
    пояс, зсув UTC, інтервал синхронізації, звуковий сигнал);
  - список задач, heartbeat, ідемпотентна відправка офлайн-подій таймера
    (`client_event_id`), створення тайм-сесії `esp32` із події `timer_stopped`.
- **Вебконсоль** на `/`: вхід, огляд конфліктів, задачі, залежності, плани,
  календар, документи, час, пристрої та адміністрування; українська й англійська
  локалізації.

## Структура

- `app/models.py`, `app/enums.py`, `app/schemas.py` – моделі, перелічувані типи,
  Pydantic-схеми.
- `app/api/routers/` – маршрути REST API (`business.py`, `admin.py`, `devices.py`,
  а також маршрути лабораторної №2).
- `app/services/` – бізнес-логіка (`conflicts.py`, `analytics.py`, `admin.py`,
  `devices.py`, `plans.py`, `audit.py`, `dependencies.py`, `ical.py`).
- `app/web/` – статична вебконсоль (HTML, CSS, JavaScript).
- `alembic/versions/` – міграції: початкова схема ЛР2 та міграція ЛР3
  `4607ef8e4538_lab3_business_logic_admin_and_devices.py`.
- `tests/` – 15 інтеграційних тестів (8 регресійних тестів ЛР2 і 7 тестів ЛР3).
- `docs/` – звіт (`report.md`), діаграми діяльності й взаємодії, OpenAPI та
  результати тестування.
- `scripts/` – демонстраційні дані, створення суперадміністратора, експорт OpenAPI.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

createdb calure
export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure"
export CALURE_SECRET_KEY="replace-with-a-random-secret-at-least-32-bytes"
export CALURE_BACKUP_DIR="./backups"

alembic upgrade head
python scripts/seed_demo.py
uvicorn app.main:app --reload
```

- Вебконсоль: <http://127.0.0.1:8000/>
- Swagger UI: <http://127.0.0.1:8000/docs>
- Перевірка стану: <http://127.0.0.1:8000/health>

Демонстраційні облікові записи після `seed_demo.py`:

- `vadym@calure.local` / `password123` – власник команди, суперадміністратор;
- `member@calure.local` / `password123` – учасник команди.

Створити окремого суперадміністратора:

```bash
python scripts/create_admin.py admin@example.com "StrongPass123" "Адміністратор"
```

## Тести

```bash
createdb calure_test
export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_test"
export CALURE_BACKUP_DIR="/tmp/calure_lab3_backups"
pytest -v
```

Очікуваний результат: `15 passed`.

## Основні нові маршрути

| Метод і шлях | Призначення |
|---|---|
| `GET /api/v1/teams/{id}/conflicts` | Конфлікти планування та пропозиції |
| `GET /api/v1/teams/{id}/priority` | Рейтинг пріоритету задач |
| `POST /api/v1/teams/{id}/plans/generate` | Генерація чернетки плану |
| `GET/POST /api/v1/plans/{id}/comments` | Коментарі до плану |
| `GET /api/v1/teams/{id}/analytics/plan-fact` | Аналітика план/факт |
| `POST /api/v1/teams/{id}/devices/pairing-codes` | Код підключення ESP32 |
| `GET/PATCH/DELETE /api/v1/devices/{id}` | Керування пристроєм і налаштуваннями |
| `POST /api/v1/iot/pair` | Підключення пристрою за кодом |
| `GET /api/v1/iot/me`, `/iot/tasks` | Стан пристрою, налаштування, задачі |
| `POST /api/v1/iot/heartbeat` | Ознака зв’язку та синхронізація налаштувань |
| `POST /api/v1/iot/events` | Ідемпотентна синхронізація офлайн-подій |
| `/api/v1/admin/*` | Користувачі, налаштування, копії, експорт/імпорт, аудит |
| `GET /api/v1/users/me/export`, `DELETE /api/v1/users/me` | GDPR: експорт і видалення |
