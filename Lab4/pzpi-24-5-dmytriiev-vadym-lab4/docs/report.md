---
title: "з дисципліни “Аналіз та рефакторинг коду програмного забезпечення”\nна тему “Розробка IoT-клієнта та функцій налаштування для програмної системи Calure”"
report-type: "ЗВІТ ДО ЛАБОРАТОРНОЇ РОБОТИ №4"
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

Мета роботи – розробити програмне забезпечення IoT-клієнта Calure для пристрою ESP32, який реалізує бізнес-логіку таймера навчання, відображення найближчого дедлайну, налаштування через BLE й сервер, офлайн-журнал подій та синхронізацію з серверною частиною, а також перевірити його роботу.

Завдання:

1. Розробити будову програмного забезпечення IoT-клієнта.
2. Створити UML-діаграму прецедентів для IoT-клієнта.
3. Розробити бізнес-логіку (математичну обробку даних предметної області) та функції налаштування IoT-клієнта.
4. Створити UML-діаграму діяльності для IoT-клієнта.
5. Реалізувати бізнес-логіку та функції налаштування IoT-клієнта.
6. Перевірити роботу IoT-клієнта.
7. Оновити програмний код у репозиторії GitHub та створити звіт.

IoT-клієнт є частиною програмної системи Calure й взаємодіє з REST API лабораторної роботи №3 [@lab3] через HTTPS. Пристрій ESP32 виконує роль настільного таймера: показує рекомендовану задачу та найближчий дедлайн, відраховує активний час роботи, зберігає події таймера офлайн і надсилає їх на сервер, де подія `timer_stopped` перетворюється на тайм-сесію з джерелом `esp32`.

# БУДОВА ПРОГРАМНОГО ЗАБЕЗПЕЧЕННЯ IOT-КЛІЄНТА

## Призначення та апаратна платформа

Обрано платформу ESP32 DevKit (ESP32-WROOM-32) через наявність Wi-Fi 2,4 ГГц, Bluetooth Low Energy, достатньої кількості GPIO, апаратних таймерів і підтримки Arduino framework та PlatformIO [@esp32] [@platformio]. Апаратна конфігурація прототипу наведена в таблиці @tbl:hardware.

: Апаратні компоненти IoT-клієнта {#tbl:hardware}

| Компонент | Підключення / параметри | Призначення |
|---|---|---|
| ESP32 DevKit | USB 5 В, Wi-Fi 2,4 ГГц, BLE 4.2+ | Обчислення, мережа, BLE, керування |
| Дисплей SSD1306 | I2C, SDA – GPIO21, SCL – GPIO22, адреса 0x3C | Час, задача, дедлайн, стан зв’язку |
| Енкодер KY-040 | A – GPIO32, B – GPIO33 | Навігація списком задач |
| Кнопка | GPIO27, `INPUT_PULLUP`, активний LOW | Коротке натискання – старт/пауза, довге – синхронізація |
| П’єзодинамік | GPIO25 | Звукове підтвердження завершення сесії |
| Flash / NVS | внутрішня пам’ять ESP32 | Налаштування, токен, журнал і кеш задач |

У програмному забезпеченні використано Arduino framework для ESP32 [@arduino], бібліотеку Adafruit SSD1306, штатні `WiFiClientSecure`, `HTTPClient`, `BLEDevice`, `Preferences`, `LittleFS` та FreeRTOS-чергу команд [@freertos]. Власний JSON-парсер і серіалізатор `json.cpp` реалізує RFC 8259 [@rfc8259] і не залежить від сторонніх бібліотек, тому те саме ядро компілюється й для Linux.

## Програмна архітектура

Програмне забезпечення розділено на переносне ядро та апаратний шар (таблиця @tbl:modules). Переносне ядро `calure_core.{hpp,cpp}` і `json.{hpp,cpp}` не містить викликів Arduino та відповідає за налаштування, розбір дат, оцінювання пріоритету задач, скінченний автомат таймера, офлайн-журнал і формування JSON-запитів. Апаратний шар ESP32 містить збереження в NVS і LittleFS, HTTPS-транспорт, BLE-сервіс, дисплей і головний цикл із опитуванням енкодера та кнопки. Для перевірки без фізичної плати створено host-симулятор `calure_iot_sim`, який використовує те саме ядро й передає HTTP-запити через `curl`.

: Модулі програмного забезпечення IoT-клієнта {#tbl:modules}

| Модуль | Середовище | Відповідальність |
|---|---|---|
| `json.hpp`, `json.cpp` | ESP32 і host | Розбір і серіалізація JSON, UTF-8 та `\uXXXX` |
| `calure_core.hpp`, `calure_core.cpp` | ESP32 і host | Налаштування, дати, пріоритети, таймер, журнал, протокол |
| `config_store.*` | ESP32 | Збереження налаштувань, Wi-Fi, сервера й токена в NVS |
| `journal_store.*` | ESP32 | Офлайн-журнал і кеш задач у LittleFS |
| `http_transport.*` | ESP32 | HTTPS-запити `WiFiClientSecure` + `HTTPClient` |
| `ble_service.*` | ESP32 | BLE-сервіс команд і статусу |
| `ui_display.*` | ESP32 | Виведення на SSD1306 128×64 |
| `calure_timer.ino` | ESP32 | Ініціалізація, енкодер, кнопка, періодична синхронізація |
| `simulator/main.cpp`, `host_transport.cpp` | host | CLI-симулятор пристрою з `curl`-транспортом |
| `tests/test_core.cpp` | host | 131 модульна перевірка ядра |

# БІЗНЕС-ЛОГІКА IOT-КЛІЄНТА

## Оцінювання пріоритету задач і вибір рекомендації

Пристрій отримує від сервера список задач із полями `status`, `priority`, `due_at`, `estimate_minutes`. Для локального впорядкування використовується оцінка від 0 до 100:

`S = 30·(w/4) + 60·u + 10·[status = in_progress]`,

де `w` – вага пріоритету (1–4 для `low`…`critical`), `u` – терміновість: для простроченої задачі `u = 1`, інакше `u = max(0, 1 - t/168)` для `t` годин до дедлайну; задачі без дедлайну мають `u = 0`. Задачі в статусах `done` і `cancelled` отримують оцінку 0. Рекомендованою вважається активна задача з максимальною оцінкою; за рівних оцінок – із ранішим дедлайном. Найближчий дедлайн визначається як мінімальний `due_at` серед незавершених задач; якщо він у минулому, дисплей показує позначку `OVERDUE`. Формула відрізняється від серверної відсутністю глибини залежностей (пристрій не завантажує граф залежностей), але зберігає ту саму логіку ваг і терміновості.

```cpp
 1 double task_score(const TaskItem& task, long long now) {
 2     if (is_task_done(task)) return 0.0;
 3     double weight = static_cast<double>(priority_weight(task.priority));
 4     double urgency = urgency_score(task, now);
 5     double status_bonus = task.status == "in_progress" ? 10.0 : 0.0;
 6     double score = 30.0 * (weight / 4.0) + 60.0 * urgency + status_bonus;
 7     if (score > 100.0) score = 100.0;
 8     return std::round(score * 10.0) / 10.0;
 9 }
10 
11 std::vector<TaskItem> sort_tasks_by_urgency(std::vector<TaskItem> tasks, long long now) {
12     std::sort(tasks.begin(), tasks.end(),
13               [now](const TaskItem& a, const TaskItem& b) {
14                   double score_a = task_score(a, now);
15                   double score_b = task_score(b, now);
16                   if (std::fabs(score_a - score_b) > 0.05) return score_a > score_b;
17                   if (a.has_due != b.has_due) return a.has_due;
18                   if (a.has_due && a.due_epoch != b.due_epoch) return a.due_epoch < b.due_epoch;
19                   return a.title < b.title;
20               });
21     return tasks;
22 }
23 
24 const TaskItem* nearest_deadline_task(const std::vector<TaskItem>& tasks, long long now) {
25     (void)now;
26     const TaskItem* best = nullptr;
27     for (const TaskItem& task : tasks) {
28         if (is_task_done(task) || !task.has_due) continue;
29         if (!best || task.due_epoch < best->due_epoch) {
30             best = &task;
31         }
32     }
33     return best;
34 }
35 
36 const TaskItem* recommended_task(const std::vector<TaskItem>& tasks, long long now) {
37     const TaskItem* best = nullptr;
38     double best_score = -1.0;
39     for (const TaskItem& task : tasks) {
```

Розбір дат виконується власними алгоритмами переведення цивільної дати в днини від 1970 року та назад, тому код не залежить від системної часової зони й коректно працює як на ESP32, так і на Linux. Час зберігається в UTC, а на дисплей виводиться з урахуванням `utc_offset_minutes` із налаштувань.

## Скінченний автомат таймера

Таймер реалізовано як скінченний автомат зі станами `Idle`, `Running`, `Paused` (рисунок @fig:activity). Перехід `start` дозволений лише зі стану `Idle` і потребує вибраної задачі; `pause` – лише з `Running`; `resume` – лише з `Paused`; `stop` – із `Running` або `Paused`. Під час паузи активний час не накопичується: при `pause` різниця `now - segment_started_at` додається до `accumulated_seconds`, а при `resume` починається новий сегмент. Метод `elapsed(now)` повертає активний час без урахування пауз.

Під час `stop` формується результат `TimerStopResult`: `ended_at = now`, `duration_seconds = accumulated_seconds`, `started_at = ended_at - duration_seconds`. Нормалізація початку до активного вікна потрібна тому, що сервер перевіряє узгодженість `duration_seconds` із різницею `ended_at - started_at` (допуск 2 с) і створює тайм-сесію з цього діапазону; виключення пауз із тривалості зберігається. Стан таймера серіалізується в JSON і відновлюється після перезапуску host-симулятора; на ESP32 поточний стан таймера живе в пам’яті, а завершені події зберігаються в `LittleFS`.

```cpp
 1 bool Timer::start(long long now, std::string& error) {
 2     if (state_ != TimerState::Idle) {
 3         error = "Timer is already running or paused";
 4         return false;
 5     }
 6     if (task_id_.empty()) {
 7         error = "Select a task before starting the timer";
 8         return false;
 9     }
10     state_ = TimerState::Running;
11     session_started_at_ = now;
12     segment_started_at_ = now;
13     accumulated_seconds_ = 0;
14     error.clear();
15     return true;
16 }
17 
18 bool Timer::pause(long long now, std::string& error) {
19     if (state_ != TimerState::Running) {
20         error = "Timer is not running";
21         return false;
22     }
23     if (now < segment_started_at_) {
24         error = "Clock moved backwards";
25         return false;
26     }
27     accumulated_seconds_ += now - segment_started_at_;
28     state_ = TimerState::Paused;
29     segment_started_at_ = 0;
30     error.clear();
31     return true;
32 }
33 
34 bool Timer::resume(long long now, std::string& error) {
35     if (state_ != TimerState::Paused) {
36         error = "Timer is not paused";
37         return false;
38     }
39     state_ = TimerState::Running;
40     segment_started_at_ = now;
41     error.clear();
42     return true;
43 }
44 
45 TimerStopResult Timer::stop(long long now) {
46     TimerStopResult result;
47     if (state_ == TimerState::Idle) {
48         result.error = "Timer is not running";
49         return result;
50     }
51     if (state_ == TimerState::Running) {
52         if (now < segment_started_at_) {
53             result.error = "Clock moved backwards";
54             return result;
55         }
56         accumulated_seconds_ += now - segment_started_at_;
57     }
58     result.ok = true;
59     result.ended_at = now;
60     result.duration_seconds = static_cast<int>(accumulated_seconds_);
61     // The server validates duration against ended_at - started_at.  Pauses are
62     // excluded from active time, so the reported start is the active window.
63     result.started_at = now - accumulated_seconds_;
64     state_ = TimerState::Idle;
65     session_started_at_ = 0;
66     segment_started_at_ = 0;
67     accumulated_seconds_ = 0;
68     return result;
69 }
```

## Офлайн-журнал та ідемпотентна синхронізація

Кожна зміна стану таймера або вибір задачі створює подію з унікальним `client_event_id` вигляду `<префікс>-<epoch>-<лічильник>`, типом (`task_selected`, `timer_started`, `timer_paused`, `timer_resumed`, `timer_stopped`), часом і задачею. Подія одразу додається до журналу й зберігається у файл, тому при відсутності мережі вона не втрачається. Журнал не приймає повторний `client_event_id`, зберігає лічильник спроб `attempts`, стан `synced`, `rejected` і текст останньої помилки.

Під час синхронізації всі pending-події пакетно надсилаються на `POST /api/v1/iot/events`. Для події `timer_stopped` у поле `payload` додаються `started_at`, `ended_at` і `duration_seconds`; для інших подій – порожній об’єкт. Відповідь сервера містить масив `results` зі статусами `accepted`, `duplicate` або `rejected`. Статуси `accepted` і `duplicate` переводять подію в `synced` (повторна відправка не створює дубль сесії на сервері), а `rejected` позначається причиною й більше не надсилається. Після успішної синхронізації synced-події можна прибрати командою `prune`.

```cpp
 1 bool Journal::enqueue(const JournalEvent& event, std::string* error) {
 2     if (event.client_event_id.empty()) {
 3         if (error) *error = "client_event_id must not be empty";
 4         return false;
 5     }
 6     if (find(event.client_event_id) != nullptr) {
 7         if (error) *error = "Duplicate client_event_id";
 8         return false;
 9     }
10     events_.push_back(event);
11     if (error) error->clear();
12     return true;
13 }
```

```cpp
 1 void Journal::apply_sync_results(const Json& response, std::string* summary) {
 2     int accepted = 0, duplicate = 0, rejected = 0;
 3     const Json* results = response.get("results");
 4     if (results && results->is_array()) {
 5         for (const Json& item : results->items()) {
 6             std::string client_id = item.get_string("client_event_id");
 7             std::string status = item.get_string("status");
 8             if (status == "accepted") {
 9                 mark_synced(client_id);
10                 ++accepted;
11             } else if (status == "duplicate") {
12                 mark_synced(client_id);
13                 ++duplicate;
14             } else if (status == "rejected") {
15                 mark_rejected(client_id, item.get_string("detail", "rejected by server"));
16                 ++rejected;
17             }
18         }
19     }
20     if (summary) {
21         char buffer[96];
22         std::snprintf(buffer, sizeof(buffer), "accepted=%d duplicate=%d rejected=%d",
23                       accepted, duplicate, rejected);
24         *summary = buffer;
25     }
26 }
```

## Протокол взаємодії з сервером

Пристрій використовує підмножину IoT-протоколу серверної частини: `POST /api/v1/iot/pair` (одноразовий код → токен), `GET /api/v1/iot/tasks` (задачі й налаштування), `POST /api/v1/iot/heartbeat` (ознака зв’язку та отримання актуальних налаштувань), `POST /api/v1/iot/events` (пакет подій). Запити містять заголовок `Authorization: Bearer <device_token>`; токен зберігається в NVS і не потрапляє в журнал. На сервері зберігається лише SHA-256-хеш токена. Для локального стенда з самопідписаним сертифікатом передбачено режим `setInsecure()`, а для промислового розгортання – перевірка кореневого сертифіката через `setCACert()`.

# ФУНКЦІЇ НАЛАШТУВАННЯ ТА ІНТЕРФЕЙС

## Налаштування й збереження параметрів

Налаштування описані структурою `DeviceSettings`: `locale` (`uk` або `en`), `timezone`, `utc_offset_minutes` (−720…840), `brightness` (1…100), `work_minutes` (5…120), `break_minutes` (1…60), `sync_interval_seconds` (10…3600), `display_timeout_seconds` (10…600), `buzzer`. Функція `validate_settings` перевіряє всі діапазони перед збереженням; на ESP32 параметри записуються в NVS через `Preferences` як JSON-рядок, на host-симуляторі – у файл `settings.json`. Налаштування можна змінити двома шляхами:

- локально через BLE-команду `SET key=value;key2=value2` або в симуляторі `settings set key value`;
- централізовано на сервері через `PATCH /api/v1/devices/{id}` у вебконсолі; пристрій отримує нові значення у відповіді `heartbeat` або `GET /iot/tasks` і зберігає їх локально.

```cpp
 1 bool validate_settings(const DeviceSettings& s, std::string& error) {
 2     auto fail = [&error](const std::string& text) {
 3         error = text;
 4         return false;
 5     };
 6     if (s.locale != "uk" && s.locale != "en") {
 7         return fail("locale must be 'uk' or 'en'");
 8     }
 9     if (s.timezone.empty() || s.timezone.size() > 64) {
10         return fail("timezone must contain 1..64 characters");
11     }
12     if (s.utc_offset_minutes < -720 || s.utc_offset_minutes > 840) {
13         return fail("utc_offset_minutes must be between -720 and 840");
14     }
15     if (s.brightness < 1 || s.brightness > 100) {
16         return fail("brightness must be between 1 and 100");
17     }
18     if (s.work_minutes < 5 || s.work_minutes > 120) {
19         return fail("work_minutes must be between 5 and 120");
20     }
21     if (s.break_minutes < 1 || s.break_minutes > 60) {
22         return fail("break_minutes must be between 1 and 60");
23     }
24     if (s.sync_interval_seconds < 10 || s.sync_interval_seconds > 3600) {
25         return fail("sync_interval_seconds must be between 10 and 3600");
26     }
27     if (s.display_timeout_seconds < 10 || s.display_timeout_seconds > 600) {
28         return fail("display_timeout_seconds must be between 10 and 600");
29     }
30     error.clear();
```

BLE-сервіс ESP32 містить характеристику команд (запис) і характеристику статусу (читання/сповіщення). Команди передаються в головний цикл через FreeRTOS-чергу, щоб уникнути виконання мережевих операцій у контексті BLE-задачі. Таблиця @tbl:ble описує команди налаштування.

: Команди BLE та симулятора для налаштування {#tbl:ble}

| Команда BLE | Команда симулятора | Дія |
|---|---|---|
| `WIFI ssid\|pass` | – | Зберегти Wi-Fi і підключитися |
| `SERVER url` | змінна `CALURE_SERVER_URL` | Змінити адресу сервера |
| `PAIR code` | `pair <code> <name> [serial]` | Підключити пристрій до команди |
| `SET brightness=80;work_minutes=50;locale=en` | `settings set brightness 80` | Змінити й перевірити параметри |
| `NEXT`, `PREV` | `select <номер>` | Вибрати задачу |
| `START`, `PAUSE`, `RESUME`, `STOP` | `timer start|pause|resume|stop` | Керування таймером |
| `SYNC` | `sync`, `sync pull`, `sync push` | Синхронізація |
| `STATUS` | `status` | Перегляд стану |

## Інтерфейс користувача

На дисплеї SSD1306 відображаються рядок стану (`CALure`, індикатори Wi-Fi, BLE, підключення), великий відлік часу `MM:SS` або `H:MM:SS`, стан `RUN`/`PAUSE`/`IDLE`, назва вибраної задачі, найближчий дедлайн у локальному часі з позначкою `OVERDUE` та кількість подій у черзі. Яскравість нижче 35 % вмикає програмне затемнення дисплея. Енкодер змінює вибрану задачу серед активних задач, відсортованих за оцінкою, і створює подію `task_selected`. Коротке натискання кнопки перемикає старт/паузу/продовження, довге натискання (понад 1,2 с) запускає повну синхронізацію. Якщо задача не вибрана, коротке натискання автоматично вибирає рекомендовану задачу. Після завершення сесії вмикається звуковий сигнал, якщо `buzzer = true`.

UML-діаграму прецедентів IoT-клієнта наведено на рисунку @fig:usecase, UML-діаграму діяльності – на рисунку @fig:activity.

![UML-діаграма прецедентів IoT-клієнта](diagrams/use-case.png){#fig:usecase width=16cm}

![UML-діаграма діяльності IoT-клієнта](diagrams/activity.png){#fig:activity width=13cm}

# ПРОГРАМНА РЕАЛІЗАЦІЯ ТА ПЕРЕВІРКА

## Структура проєкту та збірка

Прошивка розташована в `firmware/calure_timer/` і збирається PlatformIO конфігурацією `firmware/platformio.ini` для плати `esp32dev` (`framework = arduino`, `src_dir = calure_timer`, бібліотеки Adafruit SSD1306 і Adafruit GFX). Переносне ядро й host-симулятор збираються `make simulator` компілятором `g++` зі стандартом C++17; модульні тести запускаються `make test`. Наскрізний тест із сервером запускається `python3 scripts/e2e_iot.py` за умови запущеного сервера лабораторної роботи №3.

Головний цикл `calure_timer.ino` обробляє чергу BLE-команд, опитує кнопку й енкодер, кожні 500 мс оновлює дисплей і кожні `sync_interval_seconds` виконує `heartbeat`, відправку журналу та отримання задач. Збереження налаштувань і журналу виконується у `Preferences` та `LittleFS` (`config_store.cpp`, `journal_store.cpp`), HTTPS-запити – у `http_transport.cpp` через `WiFiClientSecure` і `HTTPClient`. У звіті наведено ключові фрагменти переносного ядра; повний код прошивки й симулятора доступний у репозиторії GitHub (додаток Б).

## Модульне тестування ядра

Модульні тести `tests/test_core.cpp` компілюються разом із `calure_core.cpp` і `json.cpp` та перевіряють: розбір і серіалізацію JSON (включно з `\uXXXX`), валідацію налаштувань, розбір ISO-8601 із часовими зонами та форматування дати й тривалості, оцінювання пріоритету, сортування задач, вибір найближчого дедлайну й рекомендованої задачі, переходи таймера з паузою та відновленням стану, ідемпотентність журналу, серіалізацію подій і застосування відповідей сервера (`accepted`, `duplicate`, `rejected`), розбір відповіді сервера з задачами й налаштуваннями. Виконано 131 перевірку; результат збережено у `docs/test-report.txt`.

```text
[test] JSON parser and serializer
[test] Device settings validation and serialization
[test] ISO-8601 parsing, local formatting and duration
[test] Task urgency scoring and nearest deadline
[test] Timer state machine and pause/resume
[test] Offline journal idempotency and protocol JSON
[test] Server payload parsing

131/131 checks passed. ALL TESTS PASSED
```

## Наскрізне тестування із сервером

Скрипт `scripts/e2e_iot.py` реєструє окремого користувача й команду, створює задачу та код підключення, запускає host-симулятор і перевіряє повний сценарій: підключення пристрою, отримання задач і налаштувань, локальну валідацію параметрів, зміну налаштувань на сервері й отримання їх пристроєм, вибір задачі, перехід у офлайн-режим, старт/паузу/продовження/стоп таймера, накопичення п’яти подій у журналі, невдалу спробу відправки офлайн, успішну відправку після відновлення мережі (`accepted=5`), створення тайм-сесії `esp32`, наявність п’яти подій на сервері та врахування сесії в аналітиці план/факт. Повний вивід збережено у `docs/e2e-output.txt`; фрагмент результату наведено нижче.

```text
Uploaded 5 events: accepted=5 duplicate=0 rejected=0
...
$ calure_iot_sim events
Offline journal (5 events, 0 pending):
  1. task_selected | ... | synced | attempts=2
  ...
  5. timer_stopped | ... | duration=00:03

E2E IoT RESULT: PASS
  device=07c9ece2-7091-41ad-9e22-0c9bf5d16ca3
  session=34815eb3-1a8f-43f2-8f0f-fea4645a6c82 source=esp32 duration=3s
  events=5 accepted, plan_fact.sessions_total=1
```

Переносне ядро компільовано й перевірено на Linux; код прошивки підготовлено для ESP32 Arduino/PlatformIO і фізичного пристрою. У середовищі виконання звіту не було фізичної плати ESP32, тому апаратне прошивання й тест на платі не виконувалися; протокольна взаємодія перевірена тим самим ядром через host-симулятор. Для перевірки на платі передбачено `pio run -t upload` і команди BLE з таблиці @tbl:ble.

# ВИСНОВКИ {-}

У лабораторній роботі №4 розроблено програмне забезпечення IoT-клієнта Calure для ESP32 та host-симулятор на спільному переносному ядрі C++17. Реалізовано оцінювання пріоритету задач і вибір рекомендованої задачі, визначення найближчого дедлайну з урахуванням локального часового зсуву, скінченний автомат таймера з паузою та активним часом, офлайн-журнал подій з ідемпотентною пакетною синхронізацією, валідовані налаштування пристрою з BLE-керуванням і централізованим оновленням із сервера, інтерфейс на дисплеї SSD1306 з енкодером і кнопкою. Підготовлено прошивку для ESP32 DevKit із HTTPS-транспортом, BLE-сервісом, NVS та LittleFS. Модульні тести (131/131 перевірок) і наскрізний тест із сервером підтвердили коректність бізнес-логіки та протоколу: події офлайн-сесії зберігаються, після відновлення мережі синхронізуються без дублювання й створюють тайм-сесію `esp32` у серверній аналітиці.

# ПЕРЕЛІК ДЖЕРЕЛ ПОСИЛАННЯ {-}

::: {#refs}
:::

# ДОДАТОК А. Відеозапис {.appendix}

Відеозапис демонстрації бізнес-логіки та функцій налаштування IoT-клієнта буде додано після його створення та завантаження на YouTube. Після запису потрібно вставити реальне посилання та хронологічний опис із таймкодами; сценарій запису наведено в окремому файлі `video-defense/lab4-script.md`.

# ДОДАТОК Б. Посилання на програмний код {.appendix}

Програмний код розміщено в репозиторії GitHub у каталозі `Lab4/pzpi-24-5-dmytriiev-vadym-lab4`: <https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab4/pzpi-24-5-dmytriiev-vadym-lab4>.

- `firmware/calure_timer/calure_core.hpp`, `calure_core.cpp` – переносна бізнес-логіка;
- `firmware/calure_timer/json.hpp`, `json.cpp` – JSON-парсер і серіалізатор;
- `firmware/calure_timer/calure_timer.ino` – головний цикл ESP32;
- `firmware/calure_timer/config_store.*`, `journal_store.*` – NVS і LittleFS;
- `firmware/calure_timer/http_transport.*`, `ble_service.*`, `ui_display.*` – апаратний шар;
- `firmware/platformio.ini` – конфігурація збірки ESP32;
- `simulator/main.cpp`, `simulator/host_transport.*` – host-симулятор;
- `tests/test_core.cpp` – модульні тести;
- `scripts/e2e_iot.py` – наскрізний тест із сервером;
- `docs/report.md`, `docs/diagrams/`, `docs/test-report.txt`, `docs/e2e-output.txt` – звіт, діаграми й результати.
