# Calure server (Lab 2)

Серверна частина проєкту Calure: база даних PostgreSQL, ORM SQLAlchemy 2.0,
міграції Alembic, REST API FastAPI та інтеграційні тести.

## Структура

- `app/models.py` – ORM-моделі бази даних.
- `app/schemas.py` – Pydantic-схеми запитів і відповідей.
- `app/api/routers/` – маршрути REST API.
- `app/services/` – допоміжна логіка (аудит, iCal, перевірка циклів залежностей).
- `alembic/` – міграція початкової схеми.
- `tests/` – інтеграційні тести API з PostgreSQL.
- `docs/` – OpenAPI-специфікація та діаграми.
- `scripts/` – демонстраційні дані та експорт OpenAPI.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

createdb calure
export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure"
export CALURE_SECRET_KEY="replace-with-a-random-secret-at-least-32-bytes"

alembic upgrade head
uvicorn app.main:app --reload
```

Документація Swagger UI: <http://127.0.0.1:8000/docs>.

## Тести

```bash
createdb calure_test
export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_test"
pytest
```

## Основні можливості API

- реєстрація, вхід і профіль користувача (JWT);
- команди, учасники та ролі `owner`, `admin`, `member`, `observer`;
- задачі, оцінки, дедлайни та залежності з перевіркою циклів;
- календарні події, експорт та імпорт iCalendar;
- документи, витягнуті LLM поля з джерелом і підтвердженням;
- чернетки планів, погодження та версіонування;
- тайм-сесії, агрегати план/факт, журнал аудиту.
