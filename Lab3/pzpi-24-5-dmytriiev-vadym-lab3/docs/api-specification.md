# Специфікація API Calure (лабораторна робота №3)

Повна машиночитна специфікація OpenAPI 3.1: [`openapi.json`](openapi.json)
(58 шляхів). Базовий шлях: `/api/v1`. Автентифікація користувача – `Authorization: Bearer <JWT>`;
автентифікація пристрою – `Authorization: Bearer <device_token>`. Помилки повертаються у форматі
`{"detail": "..."}` з кодами 400, 401, 403, 404, 409, 410, 422.

## Бізнес-логіка

| Метод | Шлях | Роль | Призначення |
|---|---|---|---|
| GET | `/teams/{team_id}/conflicts` | member+ | Конфлікти: `deadline_overlap`, `overload`, `dependency_deadline`, `dependency_order`, `overdue`, `unassigned`; параметр `capacity_minutes` перевизначає денну норму |
| GET | `/teams/{team_id}/priority` | member+ | Оцінка пріоритету 0–100, ризик, терміновість, глибина залежностей |
| POST | `/teams/{team_id}/plans/generate` | member+ | Генерація чернетки плану: `start_date`, `daily_capacity_minutes`, `workday_start_hour` |
| POST | `/plans/{plan_id}/comments` | member+ | Коментар до версії плану |
| GET | `/plans/{plan_id}/comments` | member+ | Список коментарів |
| POST | `/plans/{plan_id}/approve` | owner/admin | Погодження плану, попередній погоджений план стає `superseded` |
| POST | `/plans/{plan_id}/reject` | owner/admin | Відхилення плану з нотатками |
| GET | `/teams/{team_id}/analytics/plan-fact` | member+ | План/факт за задачами, виконавцями, тижнями; фільтри `start`, `end` |

## IoT-пристрої

| Метод | Шлях | Доступ | Призначення |
|---|---|---|---|
| POST | `/teams/{team_id}/devices/pairing-codes` | owner/admin | Створити одноразовий код підключення (TTL 1–60 хв) |
| GET | `/teams/{team_id}/devices` | member+ | Пристрої команди, стан `online` |
| GET/PATCH/DELETE | `/devices/{device_id}` | member+/owner/admin | Перегляд, налаштування, відкликання |
| GET | `/devices/{device_id}/events` | member+ | Журнал подій пристрою |
| POST | `/iot/pair` | публічний | Обмін коду на `device_token` (одноразово) |
| GET | `/iot/me` | пристрій | Інформація про пристрій і команду |
| POST | `/iot/heartbeat` | пристрій | Оновлення `last_seen_at`, отримання налаштувань |
| GET | `/iot/tasks` | пристрій | Активні задачі команди та найближчий дедлайн |
| POST | `/iot/events` | пристрій | Пакет подій `timer_started`, `timer_paused`, `timer_resumed`, `timer_stopped`, `task_selected`; ідемпотентність за `client_event_id` |
| GET | `/iot/events` | пристрій | Історія подій пристрою |

Подія `timer_stopped` містить `payload.started_at`, `payload.ended_at`, `payload.duration_seconds`
(перевіряється узгодженість) і створює `time_session` із джерелом `esp32`. Повторна відправка того
самого `client_event_id` повертає статус `duplicate` без дублювання сесії.

## Адміністрування (суперадміністратор)

| Метод | Шлях | Призначення |
|---|---|---|
| GET | `/admin/stats` | Кількість користувачів, команд, задач, пристроїв онлайн, розмір БД, остання копія |
| GET | `/admin/users` | Пошук і перегляд користувачів |
| PATCH | `/admin/users/{user_id}` | Активність і права суперадміністратора |
| POST | `/admin/users/{user_id}/anonymize` | Анонімізація (GDPR) |
| GET/PUT | `/admin/settings` | Налаштування системи |
| GET/POST | `/admin/backups` | Список і створення резервної копії JSON |
| GET | `/admin/backups/{id}/download` | Завантаження копії |
| POST | `/admin/backups/{id}/restore` | Відновлення (підтвердження `RESTORE`) |
| DELETE | `/admin/backups/{id}` | Видалення копії та файлу |
| GET | `/admin/export` | Експорт даних (JSON) |
| POST | `/admin/import` | Імпорт даних (підтвердження `IMPORT`) |
| GET | `/admin/audit` | Глобальний журнал аудиту |
| GET | `/admin/certificates` | Стан сертифіката TLS і строк дії |

## GDPR і користувач

| Метод | Шлях | Призначення |
|---|---|---|
| GET | `/users/me/export` | Експорт персональних даних користувача |
| PATCH | `/users/me` | Зміна імені, мови, часового поясу |
| DELETE | `/users/me` | Анонімізація та деактивація власного акаунта (заборонено, якщо користувач володіє командами) |
