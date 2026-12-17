---
title: "з дисципліни “Аналіз та рефакторинг коду програмного забезпечення”\nна тему “Розробка бізнес-логіки та функцій адміністрування серверної частини програмної системи Calure”"
report-type: "ЗВІТ ДО ЛАБОРАТОРНОЇ РОБОТИ №3"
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

Мета роботи – розробити бізнес-логіку серверної частини програмної системи Calure (виявлення конфліктів планування, оцінювання пріоритетів задач, генерація чернетки плану, аналітика план/факт), реалізувати функції адміністрування (керування користувачами, налаштування системи, резервне копіювання, експорт та імпорт даних, журнал аудиту, захист персональних даних) і протокол взаємодії з IoT-пристроєм ESP32, а також перевірити реалізацію інтеграційними тестами.

Завдання:

1. Розробити бізнес-логіку серверної частини програмної системи.
2. Розробити функції адміністрування серверної частини програмної системи.
3. Створити програмну реалізацію бізнес-логіки та функцій адміністрування.
4. Перевірити роботу серверної частини системи.
5. Створити звіт до лабораторної роботи та доповнити програмний код у репозиторії GitHub.

Робота продовжує лабораторну роботу №2: збережено схему бази даних, REST API, автентифікацію та рольовий доступ, а нові можливості реалізовано окремими сервісами, маршрутами й другою міграцією Alembic.

# БУДОВА СЕРВЕРНОЇ ЧАСТИНИ

## Архітектура та розширення лабораторної роботи №2

Серверна частина Calure побудована на FastAPI [@fastapi] із використанням SQLAlchemy 2.0 [@sqlalchemy], Alembic [@alembic] та PostgreSQL 18 [@postgresql]. У лабораторній роботі №2 було створено 11 таблиць, 8 перелічуваних типів і 30 маршрутів REST API. У лабораторній роботі №3 додано шість таблиць: `system_settings`, `plan_comments`, `devices`, `device_pairing_codes`, `device_events`, `backup_records`. Загалом схема містить 17 прикладних таблиць; другу міграцію `4607ef8e4538_lab3_business_logic_admin_and_devices.py` застосовано поверх початкової міграції `655654b35dcd_initial_schema.py`. Також додано поле `users.is_superuser`, позначку останнього входу `users.last_login_at` і дозволено `NULL` для `audit_logs.team_id`, щоб фіксувати системні адміністративні дії поза межами команди.

Специфікація OpenAPI 3.1 після розширення містить 58 шляхів. Вебконсоль є статичним односторінковим застосунком у каталозі `app/web`, який сервер віддає за маршрутом `/`; вона звертається до того самого REST API й не дублює бізнес-логіку на клієнті.

## Розподіл відповідальності між модулями

Призначення основних модулів наведено в таблиці @tbl:modules.

: Основні модулі серверної частини {#tbl:modules}

| Модуль | Відповідальність |
|---|---|
| `app/services/conflicts.py` | Виявлення конфліктів, розрахунок пріоритету, генерація розкладу |
| `app/services/analytics.py` | Агрегація план/факт за задачами, виконавцями та тижнями |
| `app/services/admin.py` | Налаштування системи, резервні копії, експорт/імпорт, анонімізація, статистика, сертифікати |
| `app/services/devices.py` | Коди підключення, токени пристроїв, ідемпотентна обробка подій, тайм-сесії ESP32 |
| `app/api/routers/business.py` | Маршрути конфліктів, пріоритетів і аналітики |
| `app/api/routers/admin.py` | Маршрути суперадміністратора |
| `app/api/routers/devices.py` | Маршрути керування пристроями та протокол `/iot` |
| `app/api/deps.py` | Залежності автентифікації користувача, суперадміністратора й пристрою |
| `app/api/routers/plans.py` | Генерація плану, коментарі, погодження, відхилення |

# БІЗНЕС-ЛОГІКА СЕРВЕРНОЇ ЧАСТИНИ

## Виявлення конфліктів планування

Маршрут `GET /api/v1/teams/{team_id}/conflicts` повертає перелік конфліктів, згрупованих за типами та рівнями важливості, із suggested-пропозиціями. Виявлено шість типів конфліктів:

- `deadline_overlap` – два активні дедлайни відстоять менш ніж на 12 годин; для одного виконавця важливість `critical`, для різних – `medium`;
- `overload` – сума оцінок активних задач виконавця на одну календарну добу в часовому поясі `Europe/Kyiv` перевищує денну ємність (240 хв за замовчуванням або значення з налаштувань команди/запиту); при перевищенні у 1,5 раза й більше важливість `critical`;
- `dependency_deadline` – дедлайн задачі-наступника раніший за дедлайн попередньої задачі;
- `dependency_order` – задача перебуває в статусі `in_progress` або `done`, але її попередник ще не завершений;
- `overdue` – активна задача прострочена; після трьох днів прострочення важливість підвищується до `high`;
- `unassigned` – пріоритетна задача (`high` або `critical`) без виконавця з дедлайном у найближчі три доби.

Кожен конфлікт має детермінований ідентифікатор, список ідентифікаторів задач, структуровані деталі та перелік пропозицій. Поле `auto_applied` завжди дорівнює `false`: система не змінює задачі й дедлайни автоматично, рішення залишається за користувачем. Фрагмент обчислення перевантаження наведено нижче.

```python
 1     # 2. Per-assignee daily load above the configured capacity.
 2     daily_load: dict[tuple[uuid.UUID, date], list] = defaultdict(list)
 3     for task in by_id.values():
 4         if (
 5             task.assignee_id is None
 6             or task.estimate_minutes is None
 7             or task.due_at is None
 8         ):
 9             continue
10         local_due = task.due_at.astimezone(KYIV)
11         daily_load[(task.assignee_id, local_due.date())].append(task)
12     for (assignee_id, due_date), tasks in daily_load.items():
13         planned = sum(task.estimate_minutes or 0 for task in tasks)
14         if planned <= daily_capacity_minutes:
15             continue
16         ratio = planned / daily_capacity_minutes
17         severity = "critical" if ratio >= 1.5 else "high"
18         conflicts.append(
19             {
20                 "id": f"overload:{assignee_id}:{due_date.isoformat()}",
21                 "type": "overload",
22                 "severity": severity,
23                 "message": (
24                     f"Навантаження виконавця на {due_date.strftime('%d.%m.%Y')} "
25                     f"становить {planned} хв при нормі {daily_capacity_minutes} хв."
26                 ),
27                 "task_ids": sorted([task.id for task in tasks], key=str),
28                 "user_id": assignee_id,
29                 "details": {
30                     "date": due_date.isoformat(),
31                     "planned_minutes": planned,
32                     "capacity_minutes": daily_capacity_minutes,
33                     "overload_percent": round((ratio - 1.0) * 100, 1),
```

## Оцінювання пріоритету задач

Маршрут `GET /api/v1/teams/{team_id}/priority` впорядковує активні задачі за прозорою формулою. Вага пріоритету `w` дорівнює 1, 2, 3 або 4 для `low`, `medium`, `high`, `critical`. Терміновість `u` дорівнює 1 для прострочених задач або `max(0, 1 - t / 168)`, де `t` – кількість годин до дедлайну; задачі без дедлайну мають `u = 0`. Глибина залежностей `d` – довжина найдовшого ланцюжка задач-наступників, що залежать від поточної задачі. Підсумкова оцінка:

`S = 30·(w/4) + 45·u + 15·min(d,5)/5 + 10·[status = in_progress]`.

Оцінка лежить у діапазоні від 0 до 100; рівень ризику визначається порогами 75 (`critical`), 55 (`high`), 35 (`medium`), нижче – `low`. Така формула враховує не лише дедлайн, а й те, наскільки задача блокує інші задачі команди.

```python
 1 def calculate_priority(task, now: datetime, dependency_depth: int) -> dict:
 2     """Compute a transparent 0..100 priority score for a task.
 3 
 4     Formula: 30 * (priority weight / 4) + 45 * urgency + 15 * (depth / 5)
 5     + 10 * (status == in_progress).  Urgency grows linearly as the deadline
 6     approaches within seven days; overdue tasks have urgency 1.0.
 7     """
 8     weight = PRIORITY_WEIGHTS[task.priority]
 9     hours_until = None
10     if task.due_at is not None:
11         due = task.due_at
12         if due.tzinfo is None:
13             due = due.replace(tzinfo=timezone.utc)
14         hours_until = (due - now).total_seconds() / 3600.0
15         urgency = 1.0 if hours_until <= 0 else max(0.0, 1.0 - hours_until / 168.0)
16     else:
17         urgency = 0.0
18     status_bonus = 10.0 if task.status == TaskStatus.IN_PROGRESS else 0.0
19     score = (
20         30.0 * (weight / 4.0)
21         + 45.0 * urgency
22         + 15.0 * (min(dependency_depth, 5) / 5.0)
23         + status_bonus
24     )
25     if score >= 75:
26         risk = "critical"
27     elif score >= 55:
28         risk = "high"
29     elif score >= 35:
30         risk = "medium"
31     else:
32         risk = "low"
33     return {
34         "priority_score": round(score, 1),
35         "urgency_score": round(urgency * 100.0, 1),
36         "priority_weight": weight,
37         "dependency_depth": dependency_depth,
38         "hours_until_due": round(hours_until, 1) if hours_until is not None else None,
39         "risk_level": risk,
40     }
```

## Формування чернетки плану

Маршрут `POST /api/v1/teams/{team_id}/plans/generate` створює чернетку плану з новою версією. Вхідні параметри: дата початку `start_date`, денна ємність `daily_capacity_minutes` (30–1440 хв), година початку робочого дня `workday_start_hour` (0–23) і необов’язкові нотатки. Алгоритм працює детерміновано:

1. Завантажуються активні задачі команди (`todo`, `in_progress`, `blocked`) та їхні залежності.
2. Для кожної задачі обчислюється оцінка пріоритету за формулою з попереднього підрозділу.
3. Серед готових задач (усі попередники вже заплановані) вибирається задача з максимальною оцінкою; за рівних оцінок – із ранішим дедлайном, далі – за ідентифікатором.
4. Задача розподіляється в календарі виконавця: початок не раніше ніж завершення всіх попередників і вільного часу виконавця; робочі дні – понеділок–п’ятниця, робочий інтервал починається об 09:00 у часовому поясі `Europe/Kyiv`, тривалість задачі може розбиватися на кілька денних сегментів.
5. Задачі без оцінки або з циклом залежностей потрапляють до списку `unscheduled` із причиною.

UML-діаграму діяльності серверної частини наведено на рисунку @fig:activity.

![UML-діаграма діяльності серверної частини](diagrams/activity.png){#fig:activity width=13cm}

Результат зберігається як JSONB-знімок `snapshot.schedule`: перелік позицій із часом початку й завершення в UTC, тривалістю, оцінкою пріоритету, залежностями, сегментами та ознакою `late`. Фрагмент вибору готової задачі й розподілу часу наведено нижче.

```python
 1     while remaining:
 2         ready = [
 3             task
 4             for task in (by_id[task_id] for task_id in remaining)
 5             if all(pred not in remaining for pred in dependencies.get(task.id, []))
 6         ]
 7         if not ready:
 8             # Defensive guard: cycles are rejected by the API, but keep the
 9             # planner total if legacy data contains one.
10             for task_id in sorted(remaining, key=str):
11                 unscheduled.append(
12                     {"task_id": str(task_id), "reason": "dependency_cycle"}
13                 )
14             break
15         ready.sort(
16             key=lambda task: (
17                 -scores[task.id],
18                 task.due_at or datetime.max.replace(tzinfo=timezone.utc),
19                 str(task.id),
20             )
21         )
22         task = ready[0]
23         remaining.remove(task.id)
24         minutes = task.estimate_minutes
25         if minutes is None or minutes <= 0:
26             unscheduled.append(
27                 {"task_id": str(task.id), "reason": "missing_estimate_minutes"}
28             )
29             continue
30         cursor = assignee_cursor.get(task.assignee_id, start_local)
31         earliest = start_local
32         for pred_id in dependencies.get(task.id, []):
33             pred_end = finished_end.get(pred_id)
34             if pred_end is not None and pred_end > earliest:
35                 earliest = pred_end
36         first_start, last_end, segments = _allocate(
37             cursor,
38             earliest,
39             minutes,
40             workday_start_hour,
41             daily_capacity_minutes,
42         )
43         assignee_cursor[task.assignee_id] = last_end
44         finished_end[task.id] = last_end
45         scheduled[task.id] = {
46             "task_id": str(task.id),
47             "title": task.title,
48             "assignee_id": str(task.assignee_id) if task.assignee_id else None,
49             "start_at": first_start.astimezone(timezone.utc).isoformat(),
50             "end_at": last_end.astimezone(timezone.utc).isoformat(),
51             "planned_minutes": minutes,
52             "priority_score": scores[task.id],
53             "depends_on_task_ids": [
54                 str(pred_id) for pred_id in dependencies.get(task.id, [])
55             ],
56             "segments": segments,
57             "late": bool(task.due_at and last_end > task.due_at),
58         }
59 
60     entries = sorted(
```

## Аналітика план/факт

Маршрут `GET /api/v1/teams/{team_id}/analytics/plan-fact` формує звіт про виконання плану. Заплановані хвилини беруться з поля `tasks.estimate_minutes`, фактичні – із суми `time_sessions.duration_seconds` за задачею з переведенням у хвилини. Відхилення обчислюється як `(actual - planned) / planned · 100 %`; якщо план дорівнює нулю, а факт більший за нуль, відхилення становить 100 %. Додатково обчислюються відсоток завершених задач, кількість сесій, розподіл за виконавцями та за календарними тижнями ISO. Підтримуються фільтри `start` і `end` для обмеження періоду тайм-сесій. Відомості про фактичні сесії з ESP32 надходять із протоколу `/iot/events`.

## Версіонування плану та коментарі

Кожна чернетка отримує наступний номер версії в межах команди; обмеження `UNIQUE(team_id, version)` гарантує унікальність на рівні бази даних. Погодження доступне лише власнику або адміністратору команди: маршрут `POST /api/v1/plans/{id}/approve` в одній транзакції переводить попередній погоджений план у статус `superseded`, а поточний – у `approved`, із записом `approved_by_id`, `approved_at` та аудитом. Відхилення доступне для не погодженого плану. Для обговорення додано таблицю `plan_comments` і маршрути `GET/POST /api/v1/plans/{id}/comments`.

# ФУНКЦІЇ АДМІНІСТРУВАННЯ СЕРВЕРНОЇ ЧАСТИНИ

## Роль суперадміністратора та керування користувачами

Для системного адміністрування введено прапорець `users.is_superuser`. Залежність `get_current_superuser` повертає `HTTP 403`, якщо користувач не має цієї ролі. Маршрути `GET /api/v1/admin/users` і `PATCH /api/v1/admin/users/{user_id}` дозволяють шукати користувачів, деактивувати й реактивувати їх, призначати або знімати права суперадміністратора. Реалізовано захист від блокування системи: адміністратор не може деактивувати власний акаунт, а зняття прав останнього активного суперадміністратора забороняється кодом `409`. Анонімізація користувача (`POST /api/v1/admin/users/{user_id}/anonymize`) заборонена для власника команд, доки права володіння не передано; вона очищає членство, змінює пошту, ім’я та пароль на недійсні й деактивує акаунт.

```python
1 def get_current_superuser(user: CurrentUser) -> User:
2     if not user.is_superuser:
3         raise HTTPException(
4             status_code=status.HTTP_403_FORBIDDEN,
5             detail="Superuser privileges required",
6         )
7     return user
8 
9 
```

## Налаштування системи та журнал аудиту

Таблиця `system_settings` зберігає один запис із ключем `system` у полі JSONB. Сервер зливає збережені значення зі значеннями за замовчуванням: `app_name`, `default_locale`, `default_timezone`, `daily_capacity_minutes`, `max_upload_mb`, `llm_enabled`, `maintenance_mode`, `retention_months`, `support_email`. Читання й зміна виконуються маршрутами `GET/PUT /api/v1/admin/settings`; зміни валідуються Pydantic-схемою `SystemSettingsUpdate` і супроводжуються записом аудиту з `team_id = NULL`. Глобальний журнал доступний через `GET /api/v1/admin/audit` із фільтрами за командою та типом сутності. Маршрут `GET /api/v1/admin/certificates` повертає суб’єкт, видавця, дату завершення та кількість днів до завершення TLS-сертифіката, шлях до якого задано змінною `CALURE_TLS_CERT_PATH`; це дає змогу контролювати строк дії сертифіката під час експлуатації.

## Резервне копіювання, експорт та імпорт даних

Резервна копія формується сервісом `admin.py` як JSON-документ із службовими полями `format = "calure-backup"`, `format_version = 1`, `created_at`, `tables` і `counts`. До копії входять 16 прикладних таблиць у порядку батько–нащадок; таблиця `backup_records` не включається, щоб відновлення даних не видаляло журнал самих копій. Значення спеціальних типів перетворюються у JSON-сумісні рядки (UUID, дати, `Decimal`, перелічувані типи) і відновлюються зворотним перетворенням за типами стовпців SQLAlchemy.

Маршрути адміністрування: `POST /api/v1/admin/backups` створює файл у каталозі `CALURE_BACKUP_DIR` і запис із розміром та SHA-256; `GET /api/v1/admin/backups` повертає перелік; `GET /api/v1/admin/backups/{id}/download` віддає файл; `POST /api/v1/admin/backups/{id}/restore` перевіряє контрольну суму, формат і підтвердження `RESTORE`, після чого в одній транзакції очищає таблиці та вставляє дані з копії; `DELETE /api/v1/admin/backups/{id}` видаляє запис і файл. Додатково `GET /api/v1/admin/export` повертає JSON-експорт, а `POST /api/v1/admin/import` приймає його з підтвердженням `IMPORT`. Невідомі таблиці та некоректна версія формату відхиляються кодом `422`.

```python
 1 def restore_payload(db: Session, payload: dict) -> dict[str, int]:
 2     if payload.get("format") != "calure-backup":
 3         raise ValueError("Unsupported backup format")
 4     if int(payload.get("format_version", 0)) != 1:
 5         raise ValueError("Unsupported backup format version")
 6     tables = payload.get("tables")
 7     if not isinstance(tables, dict):
 8         raise ValueError("Backup does not contain tables")
 9     known = {model.__table__.name: model.__table__ for model in BACKUP_MODELS}
10     for name in tables:
11         if name not in known:
12             raise ValueError(f"Unknown table in backup: {name}")
13     for model in reversed(BACKUP_MODELS):
14         db.execute(model.__table__.delete())
15     restored: dict[str, int] = {}
16     for model in BACKUP_MODELS:
17         table = model.__table__
18         rows = tables.get(table.name, [])
19         if not isinstance(rows, list):
20             raise ValueError(f"Invalid rows for table {table.name}")
21         converted = []
22         for row in rows:
23             converted.append(
24                 {
25                     column.name: _deserialize_value(column, row.get(column.name))
26                     for column in table.columns
27                 }
28             )
29         if converted:
30             db.execute(table.insert(), converted)
31         restored[table.name] = len(converted)
32     db.flush()
33     return restored
```

## Захист персональних даних

Відповідно до принципів GDPR [@gdpr] реалізовано експорт і видалення власних даних: `GET /api/v1/users/me/export` повертає профіль, членство в командах, створені й призначені задачі та тайм-сесії; `DELETE /api/v1/users/me` анонімізує акаунт, якщо користувач не володіє командами. Паролі зберігаються як PBKDF2-HMAC-SHA256 із випадковою сіллю [@owasp], доступ до команд перевіряється за роллю, а адміністративні дії журналюються. У тестах використовуються синтетичні дані без реальних персональних даних.

## Адміністрування IoT-пристроїв

Власник або адміністратор команди створює одноразовий код підключення (`POST /api/v1/teams/{id}/devices/pairing-codes`). Пристрій обмінює код на токен `calure_dev_...` через `POST /api/v1/iot/pair`; у базі зберігається лише SHA-256-хеш токена. Керування пристроями виконується маршрутами `GET /teams/{id}/devices`, `GET/PATCH/DELETE /devices/{id}`. Налаштування пристрою валідуються схемою `DeviceSettings`: яскравість 1–100 %, робочий інтервал 5–120 хв, перерва 1–60 хв, мова `uk` або `en`, часовий пояс, зсув UTC від −720 до +840 хв, інтервал синхронізації 10–3600 с, звуковий сигнал і таймаут дисплея. Пристрій вважається онлайн, якщо його `last_seen_at` оновлено протягом 120 с.

# ВЗАЄМОДІЯ СЕРВЕРНОЇ ЧАСТИНИ З КЛІЄНТАМИ ТА IOT-ПРИСТРОЯМИ

## UML-діаграма взаємодії

На рисунку @fig:sequence наведено UML-діаграму взаємодії для генерації та погодження плану. Клієнт надсилає запит із JWT-токеном; API перевіряє токен і роль, викликає сервіс планування, який читає задачі й залежності з PostgreSQL, будує розклад і повертає знімок; API створює нову версію плану й запис аудиту в транзакції та повертає `201 Created`. Погодження виконує окремий запит власника або адміністратора, який перевіряє роль, замінює попередній погоджений план і фіксує зміни в аудиті.

![UML-діаграма взаємодії серверної частини](diagrams/sequence.png){#fig:sequence width=16cm}

## Протокол синхронізації IoT-пристрою

Протокол `/iot` призначений для ESP32 та його програмного симулятора. Після підключення пристрій отримує токен, налаштування та список задач; періодично надсилає `heartbeat` і пакети офлайн-подій. Основні маршрути наведено в таблиці @tbl:iot.

: Маршрути IoT-протоколу {#tbl:iot}

| Метод і шлях | Автентифікація | Призначення |
|---|---|---|
| `POST /api/v1/iot/pair` | код підключення | Одноразовий обмін коду на токен пристрою |
| `GET /api/v1/iot/me` | токен пристрою | Дані пристрою, команди й налаштування |
| `POST /api/v1/iot/heartbeat` | токен пристрою | Оновлення часу останнього зв’язку, версія прошивки |
| `GET /api/v1/iot/tasks` | токен пристрою | Активні задачі команди, найближчий дедлайн |
| `POST /api/v1/iot/events` | токен пристрою | Пакет офлайн-подій таймера |
| `GET /api/v1/iot/events` | токен пристрою | Історія подій пристрою |

Ідемпотентність забезпечується обмеженням `UNIQUE(device_id, client_event_id)`. Якщо подія з таким ідентифікатором уже оброблена, сервер повертає статус `duplicate` із посиланням на попередній запис і не створює повторну тайм-сесію. Подія `timer_stopped` перевіряє часовий діапазон (від 1 секунди до 24 годин) і узгодженість задекларованої тривалості з різницею `ended_at - started_at` (допуск 2 секунди), після чого створює `time_session` із джерелом `esp32`. Події з задачею іншої команди відхиляються зі статусом `rejected`. Фрагмент обробки пакета наведено нижче.

```python
 1 def process_device_events(
 2     db: Session,
 3     device: Device,
 4     events: list[DeviceEventIn],
 5     *,
 6     now: datetime | None = None,
 7 ) -> list[dict]:
 8     """Apply a batch of offline device events idempotently."""
 9     now = now or datetime.now(timezone.utc)
10     team = db.get(Team, device.team_id)
11     results: list[dict] = []
12     for event in events:
13         existing = db.scalar(
14             select(DeviceEvent).where(
15                 DeviceEvent.device_id == device.id,
16                 DeviceEvent.client_event_id == event.client_event_id,
17             )
18         )
19         if existing is not None:
20             results.append(
21                 {
22                     "client_event_id": event.client_event_id,
23                     "status": "duplicate",
24                     "server_event_id": existing.id,
25                     "session_id": existing.result.get("session_id"),
26                     "detail": "Event was already processed",
27                 }
28             )
29             continue
30         task = None
31         if event.task_id is not None:
32             task = db.get(Task, event.task_id)
33             if task is None or task.team_id != device.team_id:
34                 results.append(
35                     {
36                         "client_event_id": event.client_event_id,
37                         "status": "rejected",
38                         "detail": "Task does not belong to the device team",
39                     }
40                 )
41                 continue
42         occurred_at = event.occurred_at
43         if occurred_at.tzinfo is None:
44             occurred_at = occurred_at.replace(tzinfo=timezone.utc)
45         result_payload: dict = {}
46         session = None
47         if event.event_type == "timer_stopped":
48             session, error = _build_time_session(
49                 db, device, team, task, event, occurred_at
50             )
51             if error is not None:
52                 results.append(
53                     {
54                         "client_event_id": event.client_event_id,
55                         "status": "rejected",
56                         "detail": error,
57                     }
58                 )
59                 continue
60             db.add(session)
61             db.flush()
62             result_payload["session_id"] = str(session.id)
63             result_payload["duration_seconds"] = session.duration_seconds
64         stored = DeviceEvent(
65             device_id=device.id,
66             team_id=device.team_id,
67             client_event_id=event.client_event_id,
68             event_type=event.event_type,
69             task_id=task.id if task else None,
```

## Вебконсоль та локалізація

Вебконсоль реалізовано українською та англійською мовами: статичні підписи зберігаються у словнику JavaScript, перемикання мови змінює атрибут `lang`, підписи, формат дати й часу через `Intl.DateTimeFormat` та заголовки сторінок; вибір мови зберігається в `localStorage`. Дати з полів `datetime-local` перетворюються у UTC перед надсиланням на сервер, а у відповідях сервера час зберігається з часовою зоною. Вебконсоль містить розділи огляду (конфлікти, пріоритети, план/факт), задач із залежностями, планів із коментарями й погодженням, календаря з iCalendar [@rfc5545], документів із підтвердженням витягнутих полів, тайм-сесій, пристроїв і адміністрування.

# ТЕСТУВАННЯ ТА ПЕРЕВІРКА

## Середовище тестування

Інтеграційні тести виконувалися на локальному екземплярі PostgreSQL 18.7. Використано Python 3.13.18, FastAPI 0.168.1, SQLAlchemy 2.1.10, Alembic 1.20.1, pytest 9.2.0, httpx 0.29.0. Для тестів застосовано окрему базу даних `calure_test`, схема якої створюється з ORM-метаданих, а каталог резервних копій винесено в `/tmp/calure_lab3_backups`. Окремо виконано міграцію `alembic upgrade head` на чистій базі `calure_migcheck`: створено 17 прикладних таблиць, успішно перевірено також відкат `alembic downgrade base`.

## Сценарії перевірки

Перевірено регресійні сценарії лабораторної роботи №2 (8 тестів) і нові сценарії лабораторної роботи №3 (7 тестів). Перелік наведено в таблиці @tbl:tests.

: Результати інтеграційного тестування {#tbl:tests}

| Сценарій | Перевірка | Результат |
|---|---|---|
| Регресія ЛР2 | Автентифікація, команди, задачі, цикл, iCal, документи, плани, час і аудит | Виконано |
| Конфлікти й пріоритети | Перетин дедлайнів, перевантаження, порушення залежностей, прострочення, відсутній виконавець; формула пріоритету; поріг `capacity_minutes` | Виконано |
| Генерація плану | Топологічний порядок, залежності, розбиття за днями, `unscheduled`, коментарі, права на погодження | Виконано |
| План/факт | Підсумки, відхилення, виконавці, тижні, завершені задачі | Виконано |
| Адміністрування | Заборона доступу, статистика, користувачі, налаштування, останній суперадміністратор, аудит, сертифікати | Виконано |
| Резервні копії | Створення, перелік, завантаження, експорт, відновлення з перевіркою, імпорт, видалення | Виконано |
| IoT | Підключення за кодом, повторне використання коду, налаштування, heartbeat, задачі, події, дублікат, відхилення, відкликання токена | Виконано |
| Персональні дані | Експорт профілю, блокування видалення власника команди, анонімізація | Виконано |

## Результати запуску

Команда `pytest -v` завершилася успішно: 15 тестів пройдено. У виводі зафіксовано лише попередження бібліотеки `TestClient` щодо сумісності `httpx`; функціональних помилок немає. Повний вивід збережено у файлі `docs/test-report.txt`.

```text
tests/test_lab2_regression.py ........                                   [ 53%]
tests/test_lab3.py .......                                               [100%]
======================== 15 passed, 1 warning in 2.43s ========================
```

Скрипт `scripts/export_openapi.py` сформував `docs/openapi.json` із 58 шляхами. Вебконсоль додатково перевірено в headless Chrome: виконано вхід, створення задачі, відкриття залежностей, генерацію чернетки плану, підтвердження витягнутого поля, створення коду підключення пристрою, додавання тайм-сесії й резервної копії; помилок JavaScript у консолі не зафіксовано.

# ВИСНОВКИ {-}

У лабораторній роботі №3 розширено серверну частину Calure бізнес-логікою та засобами адміністрування. Реалізовано виявлення шести типів конфліктів планування з пропозиціями без автоматичного застосування, прозоре оцінювання пріоритету задач, детерміновану генерацію чернетки плану з урахуванням залежностей і денної ємності, аналітику план/факт, версіонування планів і коментарі. Додано роль суперадміністратора, керування користувачами й налаштуваннями, журнал системного аудиту, резервне копіювання JSON із контролем SHA-256, експорт/імпорт даних, засоби GDPR та контроль сертифікатів TLS. Реалізовано IoT-протокол підключення пристроїв і ідемпотентної синхронізації офлайн-подій таймера зі створенням тайм-сесій ESP32. Інтеграційні тести (15 passed), перевірка міграцій і вебконсолі підтвердили працездатність реалізації.

# ПЕРЕЛІК ДЖЕРЕЛ ПОСИЛАННЯ {-}

::: {#refs}
:::

# ДОДАТОК А. Відеозапис {.appendix}

Відеозапис демонстрації бізнес-логіки та функцій адміністрування буде додано після його створення та завантаження на YouTube. Після запису потрібно вставити реальне посилання та хронологічний опис із таймкодами; сценарій запису наведено в окремому файлі `video-defense/lab3-script.md`.

# ДОДАТОК Б. Посилання на програмний код {.appendix}

Програмний код розміщено в репозиторії GitHub у каталозі `Lab3/pzpi-24-5-dmytriiev-vadym-lab3`: <https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab3/pzpi-24-5-dmytriiev-vadym-lab3>.

- `app/models.py`, `app/schemas.py` – моделі, перелічувані типи й схеми;
- `app/services/conflicts.py` – конфлікти, пріоритети, генератор плану;
- `app/services/analytics.py` – аналітика план/факт;
- `app/services/admin.py` – налаштування, резервні копії, експорт/імпорт, GDPR;
- `app/services/devices.py` – IoT-протокол і обробка подій;
- `app/api/routers/` – маршрути REST API, зокрема `business.py`, `admin.py`, `devices.py`;
- `app/web/` – вебконсоль українською та англійською мовами;
- `alembic/versions/4607ef8e4538_lab3_business_logic_admin_and_devices.py` – міграція ЛР3;
- `tests/test_lab3.py`, `tests/test_lab2_regression.py` – інтеграційні тести;
- `docs/report.md`, `docs/openapi.json`, `docs/api-specification.md`, `docs/diagrams/` – звіт, специфікація й діаграми.
