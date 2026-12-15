---
title: "з дисципліни “Аналіз та рефакторинг коду програмного забезпечення”\nна тему “Розробка бази даних для серверної частини програмної системи Calure та прикладного програмного інтерфейсу (API)”"
report-type: "ЗВІТ ДО ЛАБОРАТОРНОЇ РОБОТИ №2"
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

Мета роботи – спроєктувати реляційну базу даних для серверної частини програмної системи Calure, реалізувати її засобами об’єктно-реляційного відображення (ORM) та розробити REST API для взаємодії серверної частини з клієнтами.

Завдання:

1. Розробити будову програмної системи.
2. Створити UML-діаграму прецедентів для серверної частини.
3. Створити ER-діаграму даних.
4. Розробити базу даних програмної системи.
5. Створити діаграму структури бази даних.
6. Розробити функції роботи з базою даних засобами ORM.
7. Розробити API для взаємодії серверної частини з клієнтами.
8. Створити специфікацію API.
9. Реалізувати API та функції роботи з базою даних.
10. Перевірити роботу програмного коду серверної частини.

# БУДОВА ПРОГРАМНОЇ СИСТЕМИ

## Призначення серверної частини

Calure – програмна система спільного планувальника навчання. Серверна частина зберігає команди, учасників, задачі, залежності, календарні події, документи, результати автоматичного витягування полів, версії плану, тайм-сесії та журнал аудиту. Клієнтами сервера є вебзастосунок, Android-застосунок і пристрій ESP32.

Серверна частина побудована як REST API на базі FastAPI [@fastapi]. Дані зберігаються в PostgreSQL 18 [@postgresql], доступ до них виконується через SQLAlchemy 2.0 [@sqlalchemy], схема бази даних керується міграціями Alembic [@alembic]. Специфікація API формується автоматично відповідно до OpenAPI 3.1 [@openapi].

## Архітектура та взаємодія компонентів

На рисунку @fig:architecture наведено будову системи. Клієнти звертаються до REST API через HTTPS у форматі JSON. API перевіряє JWT-токен і роль користувача в команді, після чого передає запит сервісному шару. Сервіси виконують перевірку предметних обмежень, звертаються до ORM-моделей і фіксують зміни в базі даних у межах транзакції.

![Будова програмної системи Calure](diagrams/architecture.png){#fig:architecture width=16cm}

Документи зберігаються в об’єктному сховищі, а в базі даних зберігаються їхні метадані: ім’я файлу, тип, розмір, SHA-256 та службовий ключ. Зовнішній LLM-провайдер використовується для формування пропозицій щодо задач і дедлайнів; сервер зберігає ці пропозиції разом із фрагментом-джерелом і статусом підтвердження.

# ПРОЄКТУВАННЯ БАЗИ ДАНИХ

## Вимоги до даних

Під час проєктування враховано такі вимоги:

- первинні ключі – UUID, що спрощує синхронізацію з мобільним клієнтом і пристроєм ESP32;
- зовнішні ключі з політиками `CASCADE`, `RESTRICT` або `SET NULL` залежно від сутності;
- перелічувані типи PostgreSQL для ролей, статусів, пріоритетів і джерел даних;
- часові мітки з часовою зоною (`timestamptz`) для дедлайнів, подій і тайм-сесій;
- JSONB для знімків плану та журналу аудиту;
- обмеження `CHECK`, `UNIQUE` та індекси для типових запитів.

Призначення основних груп таблиць наведено в таблиці @tbl:tables.

: Призначення таблиць бази даних {#tbl:tables}

| Група | Таблиці | Призначення |
|---|---|---|
| Ідентифікація та доступ | `users`, `teams`, `team_members` | Користувачі, команди, ролі та членство |
| Планування | `tasks`, `task_dependencies`, `plans` | Задачі, зв’язки залежностей, версії плану |
| Календар | `calendar_events` | Події, імпортовані з iCal, і ручні події |
| Документи та LLM | `documents`, `extracted_fields` | Метадані документів і витягнуті поля з джерелом |
| Час і аудит | `time_sessions`, `audit_logs` | Фактичні витрати часу та журнал змін |

## Діаграма прецедентів

На рисунку @fig:use-case наведено UML-діаграму прецедентів серверної частини. Основними дійовими особами є гість, авторизований користувач, учасник команди, адміністратор або власник команди та зовнішній LLM-сервіс. Прецеденти охоплюють реєстрацію, керування командами й ролями, роботу із задачами та залежностями, календарем, документами, планами, тайм-сесіями й аудитом.

![UML-діаграма прецедентів серверної частини](diagrams/use-case.png){#fig:use-case width=17cm}

## Діаграма «сутність – зв’язок»

На рисунку @fig:er наведено ER-діаграму бази даних. Для читабельності на схемі показано ключові атрибути сутностей і основні зв’язки; повний перелік атрибутів відображено в ORM-моделях і міграції. Стрілка з позначкою «пташина лапка» вказує на сторону «багато» зв’язку `1:N`.

![ER-діаграма бази даних Calure](diagrams/er.png){#fig:er width=17cm}

Ключові зв’язки: користувач володіє командою; користувачі та команди утворюють зв’язок «багато-до-багатьох» через `team_members`; команда містить задачі, події, документи, плани, тайм-сесії й записи аудиту; документ породжує витягнуті поля; задачі можуть залежати одна від одної через таблицю `task_dependencies`.

## Структура бази даних

На рисунку @fig:db-structure наведено структуру бази даних за функціональними модулями. База містить 11 таблиць, 8 перелічуваних типів і набір індексів для зовнішніх ключів і типових запитів.

![Структура бази даних Calure](diagrams/db-structure.png){#fig:db-structure width=17cm}

Основні обмеження цілісності: `ends_at > starts_at` для календарних подій, `duration_seconds >= 0` для тайм-сесій, `confidence` у діапазоні від 0 до 1, унікальність `users.email` і пари `plans(team_id, version)`, заборона самозалежності задачі. Для командних даних застосовано каскадне видалення, для посилань на користувачів – `RESTRICT` або `SET NULL`.

# РЕАЛІЗАЦІЯ БАЗИ ДАНИХ І ОБ’ЄКТНО-РЕЛЯЦІЙНОГО ВІДОБРАЖЕННЯ

## Моделі об’єктно-реляційного відображення

Моделі описані в файлі `app/models.py` з використанням типізованого синтаксису SQLAlchemy 2.0 (`Mapped`, `mapped_column`). Перелічувані типи оголошені в `app/enums.py`, а зв’язки між сутностями – через `relationship`. Як приклад наведено модель залежності задач.

```python
 1 class TaskDependency(Base):
 2     __tablename__ = "task_dependencies"
 3     __table_args__ = (
 4         CheckConstraint(
 5             "task_id <> depends_on_task_id",
 6             name="ck_task_dependencies_not_self",
 7         ),
 8     )
 9 
10     task_id: Mapped[uuid.UUID] = mapped_column(
11         UUID(as_uuid=True),
12         ForeignKey("tasks.id", ondelete="CASCADE"),
13         primary_key=True,
14     )
15     depends_on_task_id: Mapped[uuid.UUID] = mapped_column(
16         UUID(as_uuid=True),
17         ForeignKey("tasks.id", ondelete="CASCADE"),
18         primary_key=True,
19     )
```

## Міграції схеми бази даних

Початкову схему створено автоматичною міграцією Alembic. Файл міграції `alembic/versions/655654b35dcd_initial_schema.py` створює всі таблиці, перелічувані типи, обмеження та індекси. Команди створення й застосування міграції:

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

Перевірку виконано на чистій базі даних: міграція успішно створює 11 прикладних таблиць і службову таблицю `alembic_version`.

## Обмеження цілісності та індекси

Для типових запитів створено складені та одинарні індекси: `ix_tasks_team_status`, `ix_tasks_due_at`, `ix_tasks_assignee_id`, `ix_events_team_starts_at`, `ix_time_sessions_task_started`, `ix_time_sessions_team_started`, `ix_audit_logs_team_created`, `ix_extracted_fields_document_status`. Обмеження `CHECK` і `UNIQUE` описані в моделях і дублюються в міграції, тому цілісність забезпечується на рівні СУБД, а не лише в коді застосунку.

# ПРИКЛАДНИЙ ПРОГРАМНИЙ ІНТЕРФЕЙС

## Загальні принципи

API побудовано за принципами REST: ресурси адресуються шляхами `/api/v1/...`, обмін виконується у форматі JSON, для автентифікації використовується заголовок `Authorization: Bearer <JWT>`. Специфікація OpenAPI 3.1 формується FastAPI автоматично та експортується в файл `docs/openapi.json`. Повний текстовий опис маршрутів наведено в `docs/api-specification.md`.

## Автентифікація та рольовий доступ

Паролі зберігаються у вигляді PBKDF2-HMAC-SHA256 з випадковою сіллю. Після входу користувач отримує JWT, у якому міститься ідентифікатор користувача та строк дії токена. Для командних операцій перевіряється членство в команді та роль (`owner`, `admin`, `member`, `observer`). Фрагмент перевірки ролі наведено нижче.

```python
 1 def require_team_member(
 2     db: Session,
 3     team_id: uuid.UUID,
 4     user: User,
 5     roles: set[TeamRole] | None = None,
 6 ) -> TeamMember:
 7     membership = db.get(TeamMember, (team_id, user.id))
 8     if membership is None:
 9         raise HTTPException(
10             status_code=status.HTTP_403_FORBIDDEN,
11             detail="User is not a member of this team",
12         )
13     if roles is not None and membership.role not in roles:
14         raise HTTPException(
15             status_code=status.HTTP_403_FORBIDDEN,
16             detail="Insufficient team role",
17         )
18     return membership
```

## Специфікація прикладного програмного інтерфейсу

Скорочену специфікацію основних маршрутів наведено нижче. Повна специфікація з типами запитів, відповідей і кодів помилок доступна в OpenAPI-файлі.

- **Автентифікація.** `POST /auth/register`, `POST /auth/login`, `GET /auth/me` – реєстрація, вхід і поточний користувач.
- **Користувач.** `PATCH /users/me` – зміна імені, локалі та часового поясу.
- **Команди.** `POST /teams`, `GET /teams`, `GET /teams/{id}`, `PATCH /teams/{id}`, `DELETE /teams/{id}`.
- **Учасники.** `GET /teams/{id}/members`, `POST /teams/{id}/members`, `PATCH /teams/{id}/members/{user_id}`, `DELETE /teams/{id}/members/{user_id}`.
- **Задачі.** `POST /teams/{id}/tasks`, `GET /teams/{id}/tasks`, `GET /tasks/{id}`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}`.
- **Залежності.** `POST /tasks/{id}/dependencies`, `GET /tasks/{id}/dependencies`, `DELETE /tasks/{id}/dependencies/{dep_id}`.
- **Календар.** `POST /teams/{id}/events`, `GET /teams/{id}/events`, `GET /events/{id}`, `PATCH /events/{id}`, `DELETE /events/{id}`.
- **iCalendar.** `GET /teams/{id}/calendar.ics`, `POST /teams/{id}/calendar/import`.
- **Документи.** `POST /teams/{id}/documents`, `GET /teams/{id}/documents`, `GET /documents/{id}`.
- **Витягування.** `POST /documents/{id}/extracted-fields`, `GET /documents/{id}/extracted-fields`, `GET /extracted-fields/{id}`, `POST /extracted-fields/{id}/decision`.
- **Плани.** `POST /teams/{id}/plans`, `GET /teams/{id}/plans`, `GET /plans/{id}`, `POST /plans/{id}/approve`, `POST /plans/{id}/reject`.
- **Час.** `POST /teams/{id}/time-sessions`, `GET /teams/{id}/time-sessions`, `GET /teams/{id}/time-sessions/summary`, `GET /time-sessions/{id}`.
- **Аудит.** `GET /teams/{id}/audit`.

Права доступу: публічні маршрути – реєстрація та вхід; авторизовані – профіль і власні команди; операції читання – `member` і вищі ролі; керування учасниками та погодження плану – `owner` або `admin`.

Приклад помилки валідації: сервер повертає код `422` із поясненням, якщо поле `source_quote` порожнє або дата завершення не пізніша за дату початку. Повторне підтвердження вже перевіреного поля повертає код `409`.

## Реалізація взаємодії серверної частини з базою даних

Перевірка циклів у графі залежностей виконується сервісом `dependency_would_cycle`: він завантажує зв’язки задач команди, будує список суміжності та виконує пошук у ширину від задачі-попередника. Якщо шлях приводить до поточної задачі, додавання зв’язку забороняється.

```python
 1 def dependency_would_cycle(
 2     db: Session,
 3     *,
 4     team_id: uuid.UUID,
 5     task_id: uuid.UUID,
 6     depends_on_task_id: uuid.UUID,
 7 ) -> bool:
 8     """Return True if adding the edge closes a cycle."""
 9     rows = db.execute(
10         select(
11             TaskDependency.task_id,
12             TaskDependency.depends_on_task_id,
13         )
14         .join(Task, Task.id == TaskDependency.task_id)
15         .where(Task.team_id == team_id)
16     ).all()
17     graph: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
18     for source, target in rows:
19         graph[source].append(target)
20 
21     queue: deque[uuid.UUID] = deque([depends_on_task_id])
22     visited: set[uuid.UUID] = set()
23     while queue:
24         current = queue.popleft()
25         if current == task_id:
26             return True
27         if current in visited:
28             continue
29         visited.add(current)
30         queue.extend(graph.get(current, []))
31     return False
```

Маршрут створення залежності перевіряє належність задач одній команді, відсутність дубліката, самозалежності та циклу, після чого додає запис, формує запис аудиту й підтверджує транзакцію.

```python
 1     if payload.depends_on_task_id == task.id:
 2         raise HTTPException(
 3             status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
 4             detail="Task cannot depend on itself",
 5         )
 6     dependency = db.get(
 7         TaskDependency, (task.id, payload.depends_on_task_id)
 8     )
 9     if dependency is not None:
10         raise HTTPException(
11             status_code=status.HTTP_409_CONFLICT,
12             detail="Dependency already exists",
13         )
14     predecessor = db.get(Task, payload.depends_on_task_id)
15     if predecessor is None or predecessor.team_id != task.team_id:
16         raise HTTPException(
17             status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
18             detail="Predecessor must belong to the same team",
19         )
20     if dependency_would_cycle(
21         db,
22         team_id=task.team_id,
23         task_id=task.id,
24         depends_on_task_id=payload.depends_on_task_id,
25     ):
26         raise HTTPException(
27             status_code=status.HTTP_409_CONFLICT,
28             detail="Dependency would create a cycle",
29         )
30     dependency = TaskDependency(
31         task_id=task.id,
32         depends_on_task_id=payload.depends_on_task_id,
33     )
34     db.add(dependency)
35     record_audit(
36         db,
37         team_id=task.team_id,
38         actor_id=user.id,
39         entity_type="task_dependency",
40         entity_id=task.id,
41         action="created",
42         payload={
43             "depends_on_task_id": str(payload.depends_on_task_id)
44         },
45     )
46     db.commit()
47     db.refresh(dependency)
48     return dependency
```

## Підтвердження витягнутих полів

Для керування довірою до результатів LLM кожне витягнуте поле має фрагмент-джерело та оцінку впевненості. Поле створюється зі статусом `pending`; рішення користувача переводить його в `confirmed` або `rejected`. Повторне рішення забороняється, щоб зберегти цілісність історії перевірки.

```python
 1     if field.status != ExtractionStatus.PENDING:
 2         raise HTTPException(
 3             status_code=status.HTTP_409_CONFLICT,
 4             detail="Extraction field has already been reviewed",
 5         )
 6     if payload.task_id is not None:
 7         task = db.get(Task, payload.task_id)
 8         if task is None or task.team_id != field.team_id:
 9             raise HTTPException(
10                 status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
11                 detail="Task must belong to the same team",
12             )
13         field.task_id = payload.task_id
14     field.status = ExtractionStatus(payload.status)
15     field.reviewed_by_id = user.id
16     field.reviewed_at = datetime.now(timezone.utc)
17     record_audit(
18         db,
19         team_id=field.team_id,
20         actor_id=user.id,
21         entity_type="extracted_field",
22         entity_id=field.id,
23         action=field.status.value,
24         payload={
25             "task_id": str(field.task_id) if field.task_id else None
26         },
27     )
28     db.commit()
29     db.refresh(field)
30     return field
```

# ТЕСТУВАННЯ ТА ПЕРЕВІРКА

## Середовище тестування

Інтеграційні тести виконувалися на локальному екземплярі PostgreSQL 18. Використано Python 3.13, FastAPI 0.168.1, SQLAlchemy 2.1.10, Alembic 1.20.1, pytest 9.2.0 та httpx 0.29.0. Для тестів застосовано окрему базу даних `calure_test`, схема якої створюється з ORM-метаданих, а для перевірки міграцій окремо виконано `alembic upgrade head` на чистій базі.

## Сценарії перевірки

Перевірено такі сценарії: реєстрація, вхід і профіль; створення команди, додавання учасника й розмежування ролей; створення задач, оновлення версії, заборона самозалежності та циклу; експорт та імпорт iCalendar; реєстрація документа, створення витягнутого поля й підтвердження; створення, погодження та заміна версії плану; облік тайм-сесій, агрегація план/факт і журнал аудиту. Результати наведено в таблиці @tbl:tests.

: Результати інтеграційного тестування {#tbl:tests}

| Сценарій | Перевірка | Результат |
|---|---|---|
| Автентифікація | Реєстрація, вхід, профіль | Виконано |
| Команди й ролі | Додавання учасника, перевірка прав | Виконано |
| Задачі й залежності | Створення задач, заборона циклу | Виконано |
| Календар | Експорт та імпорт iCalendar | Виконано |
| Документи й LLM | Підтвердження витягнутого поля | Виконано |
| Плани | Версіонування та погодження | Виконано |
| Час і аудит | Тайм-сесії, агрегати, журнал | Виконано |
| Здоров’я сервісу | Перевірка `/health` | Виконано |

## Результати запуску

Команда `pytest -v` завершилася успішно: 8 тестів пройдено. У виводі зафіксовано лише попередження бібліотеки TestClient щодо сумісності httpx; функціональних помилок немає. Повний вивід збережено у файлі `docs/test-report.txt`.

```text
========================= 8 passed, 1 warning in 1.09s =========================
```

Експорт OpenAPI виконано скриптом `scripts/export_openapi.py`; файл `docs/openapi.json` містить 30 шляхів і описує всі прикладні маршрути.

# ВИСНОВКИ {-}

У лабораторній роботі спроєктовано реляційну базу даних для серверної частини Calure, що містить 11 таблиць, 8 перелічуваних типів, зовнішні ключі, обмеження цілісності та індекси. Реалізовано ORM-моделі SQLAlchemy 2.0 і початкову міграцію Alembic, яка успішно застосовується до PostgreSQL 18. Розроблено REST API з JWT-автентифікацією, рольовим доступом, маршрутами для команд, задач, залежностей, календаря, документів, планів, тайм-сесій і аудиту. Специфікацію API сформовано в OpenAPI 3.1. Інтеграційні тести підтвердили працездатність основних сценаріїв взаємодії клієнта, сервера й бази даних.

# ПЕРЕЛІК ДЖЕРЕЛ ПОСИЛАННЯ {-}

::: {#refs}
:::

# ДОДАТОК А. Відеозапис {.appendix}

Відеозапис демонстрації серверної частини буде додано після його створення та завантаження на YouTube. Після запису потрібно вставити реальне посилання та хронологічний опис із таймкодами.

# ДОДАТОК Б. Посилання на програмний код {.appendix}

Програмний код розміщено в репозиторії GitHub у каталозі `Lab2/pzpi-24-5-dmytriiev-vadym-lab2`: <https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab2/pzpi-24-5-dmytriiev-vadym-lab2>.

- `app/models.py` – ORM-моделі бази даних;
- `app/schemas.py` – Pydantic-схеми запитів і відповідей;
- `app/api/routers/` – маршрути REST API;
- `app/services/` – допоміжні сервіси (аудит, iCalendar, перевірка циклів);
- `alembic/versions/655654b35dcd_initial_schema.py` – початкова міграція;
- `tests/test_api.py` – інтеграційні тести;
- `docs/openapi.json` – специфікація OpenAPI;
- `docs/api-specification.md` – текстовий опис API.
