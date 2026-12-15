# Специфікація API Calure

## Загальні відомості

- Базовий шлях: `/api/v1`.
- Формат обміну: JSON (`application/json`), крім експорту календаря (`text/calendar`).
- Автентифікація: заголовок `Authorization: Bearer <JWT>`.
- Токен отримується через `POST /api/v1/auth/login`; час життя за замовчуванням – 1440 хвилин.
- Помилки повертаються у форматі `{"detail": "..."}` з кодами `400`, `401`, `403`, `404`, `409`, `422`.
- Повна машинозчитувана специфікація: `docs/openapi.json` (OpenAPI 3.1).

## Автентифікація та користувачі

| Метод | Шлях | Призначення | Доступ |
|---|---|---|---|
| POST | `/auth/register` | Реєстрація користувача | публічний |
| POST | `/auth/login` | Отримання JWT | публічний |
| GET | `/auth/me` | Поточний користувач | авторизований |
| PATCH | `/users/me` | Зміна імені, локалі, часового поясу | авторизований |

Приклад реєстрації:

```json
POST /api/v1/auth/register
{
  "email": "vadym@calure.local",
  "display_name": "Дмитрієв Вадим",
  "password": "password123",
  "locale": "uk",
  "timezone": "Europe/Kyiv"
}
```

Відповідь `201 Created`:

```json
{
  "id": "0f0d0d8e-6d7e-4a4e-9a8e-0b6f9f1e2a11",
  "email": "vadym@calure.local",
  "display_name": "Дмитрієв Вадим",
  "locale": "uk",
  "timezone": "Europe/Kyiv",
  "is_active": true,
  "created_at": "2026-12-15T10:00:00+00:00"
}
```

## Команди та учасники

| Метод | Шлях | Призначення | Роль |
|---|---|---|---|
| POST | `/teams` | Створити команду | авторизований |
| GET | `/teams` | Команди користувача | авторизований |
| GET | `/teams/{team_id}` | Картка команди | member+ |
| PATCH | `/teams/{team_id}` | Змінити назву або опис | owner, admin |
| DELETE | `/teams/{team_id}` | Видалити команду | owner |
| GET | `/teams/{team_id}/members` | Учасники команди | member+ |
| POST | `/teams/{team_id}/members` | Додати учасника за email | owner, admin |
| PATCH | `/teams/{team_id}/members/{user_id}` | Змінити роль | owner, admin |
| DELETE | `/teams/{team_id}/members/{user_id}` | Видалити учасника | owner, admin |

Ролі: `owner`, `admin`, `member`, `observer`. Власника не можна понизити або видалити.

## Задачі та залежності

| Метод | Шлях | Призначення |
|---|---|---|
| POST | `/teams/{team_id}/tasks` | Створити задачу |
| GET | `/teams/{team_id}/tasks` | Список задач; фільтри `status`, `assignee_id`, `due_before` |
| GET | `/tasks/{task_id}` | Картка задачі |
| PATCH | `/tasks/{task_id}` | Оновити задачу; версія збільшується на 1 |
| DELETE | `/tasks/{task_id}` | Видалити задачу (owner, admin) |
| POST | `/tasks/{task_id}/dependencies` | Додати залежність |
| GET | `/tasks/{task_id}/dependencies` | Залежності задачі |
| DELETE | `/tasks/{task_id}/dependencies/{depends_on_task_id}` | Видалити залежність |

Приклад створення задачі:

```json
POST /api/v1/teams/{team_id}/tasks
{
  "title": "Підготувати ER-діаграму",
  "description": "Таблиці, ключі та зв'язки",
  "priority": "high",
  "assignee_id": "uuid-учасника",
  "estimate_minutes": 120,
  "due_at": "2026-12-20T18:00:00Z"
}
```

Залежність задається як `{"depends_on_task_id": "uuid"}`. Сервер перевіряє, що задачі належать одній команді, забороняє самозалежність і цикли.

## Календар

| Метод | Шлях | Призначення |
|---|---|---|
| POST | `/teams/{team_id}/events` | Створити подію |
| GET | `/teams/{team_id}/events` | Події; фільтри `start`, `end` |
| GET | `/events/{event_id}` | Подія |
| PATCH | `/events/{event_id}` | Оновити подію |
| DELETE | `/events/{event_id}` | Видалити подію |
| GET | `/teams/{team_id}/calendar.ics` | Експорт у iCalendar |
| POST | `/teams/{team_id}/calendar/import` | Імпорт iCalendar; тіло `{"ical_text": "..."}` |

Імпорт повертає `{"imported": N, "skipped": M}`. Повторний імпорт тієї самої події пропускається за `UID`.

## Документи та LLM-витягування

| Метод | Шлях | Призначення |
|---|---|---|
| POST | `/teams/{team_id}/documents` | Зареєструвати метадані документа |
| GET | `/teams/{team_id}/documents` | Документи команди |
| GET | `/documents/{document_id}` | Документ |
| POST | `/documents/{document_id}/extracted-fields` | Додати витягнуте поле з джерелом |
| GET | `/documents/{document_id}/extracted-fields` | Поля; фільтр `status` |
| GET | `/extracted-fields/{field_id}` | Поле |
| POST | `/extracted-fields/{field_id}/decision` | Підтвердити або відхилити поле |

Поле обов'язково містить `source_quote`; `confidence` – від 0 до 1. Рішення: `{"status": "confirmed"}` або `{"status": "rejected"}`. Повторне рішення повертає `409`.

## Плани

| Метод | Шлях | Призначення |
|---|---|---|
| POST | `/teams/{team_id}/plans` | Створити чернетку; версія призначається автоматично |
| GET | `/teams/{team_id}/plans` | Список версій |
| GET | `/plans/{plan_id}` | Версія плану |
| POST | `/plans/{plan_id}/approve` | Погодити (owner, admin) |
| POST | `/plans/{plan_id}/reject` | Відхилити з приміткою (owner, admin) |

Після погодження нової версії попередня погоджена версія отримує статус `superseded`.

## Тайм-сесії та аудит

| Метод | Шлях | Призначення |
|---|---|---|
| POST | `/teams/{team_id}/time-sessions` | Додати сесію; тривалість обчислюється сервером |
| GET | `/teams/{team_id}/time-sessions` | Сесії; фільтри `task_id`, `user_id`, `start`, `end` |
| GET | `/teams/{team_id}/time-sessions/summary` | Агрегати план/факт за задачами |
| GET | `/time-sessions/{session_id}` | Сесія |
| GET | `/teams/{team_id}/audit` | Журнал аудиту; `limit`, `offset`, `entity_type` |

Приклад відповіді агрегатів:

```json
[
  {
    "task_id": "uuid",
    "task_title": "Підготувати ER-діаграму",
    "planned_minutes": 120,
    "actual_minutes": 90,
    "sessions_count": 2
  }
]
```
