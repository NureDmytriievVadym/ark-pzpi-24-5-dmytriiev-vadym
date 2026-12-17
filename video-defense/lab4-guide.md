# ЛР№4. Покрокова інструкція для відеозахисту

**Тема:** розробка IoT-клієнта ESP32, бізнес-логіка та функції налаштування.
**Тривалість відео:** 7–9 хвилин. **Сценарій для читання:** `lab4-script.md`.

## 1. Підготовка сервера

Для демонстрації потрібен запущений сервер Calure з лабораторної роботи №3.
Можна використати вже розгорнутий стенд ЛР5 або запустити сервер ЛР3:

```bash
cd "ark-pzpi-24-5-dmytriiev-vadym/Lab3/pzpi-24-5-dmytriiev-vadym-lab3"
source .venv/bin/activate
export CALURE_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/calure_lab3_demo"
export CALURE_SECRET_KEY="demo-secret-key-at-least-32-bytes-long"
export CALURE_BACKUP_DIR="/tmp/calure_lab3_demo_backups"
alembic upgrade head
python scripts/seed_demo.py
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Перевірити: `curl http://127.0.0.1:8000/health` має повернути `{"status":"ok"}`.
У браузері відкрити `http://127.0.0.1:8000/` – вебконсоль для перегляду
пристроїв і тайм-сесій.

## 2. Підготовка IoT-клієнта й симулятора

```bash
cd "ark-pzpi-24-5-dmytriiev-vadym/Lab4/pzpi-24-5-dmytriiev-vadym-lab4"
make clean
make test          # очікувано 131/131 checks passed
make simulator     # збирає build/calure_iot_sim
export CALURE_SERVER_URL="http://127.0.0.1:8000"
export CALURE_IOT_HOME="/tmp/calure_iot_demo"
rm -rf "$CALURE_IOT_HOME"
```

Отримати код підключення (створити новий код у вебконсолі в розділі
“Пристрої” або командою):

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"vadym@calure.local","password":"password123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
TEAM=$(curl -s http://127.0.0.1:8000/api/v1/teams \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['id'])")
curl -s -X POST "http://127.0.0.1:8000/api/v1/teams/$TEAM/devices/pairing-codes" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"ttl_minutes":10}' | python3 -m json.tool
```

Запам’ятати поле `code` (наприклад, `ABCD2345`).

## 3. Покроковий план запису

| Час | Дія на екрані | Коментар за сценарієм |
|---|---|---|
| 00:00–00:35 | Титульний кадр, далі рисунок будови IoT-клієнта зі звіту | Вступ, мета, що буде показано |
| 00:35–01:25 | Показати `firmware/calure_timer/`, `calure_core.cpp`, `board_config.h`; рисунок прецедентів | Залізо ESP32, дисплей SSD1306, енкодер, кнопка, BLE/Wi-Fi, спільне переносне ядро C++17 |
| 01:25–02:25 | Термінал симулятора: `status`, `settings show`, `settings set brightness 999` (помилка), `settings set brightness 80`, `settings set work_minutes 50`, `settings set locale en` | Валідація налаштувань, діапазони, NVS/LittleFS, BLE-команди SET |
| 02:25–03:25 | `pair <КОД> "ESP32 Demo" esp32-demo-001`, `sync pull`, `tasks`, `select 1` | Підключення за одноразовим кодом, токен, отримання задач і налаштувань, формула пріоритету й рекомендована задача |
| 03:25–04:35 | `net off`, `timer start`, зачекати 3 с, `timer pause`, `timer resume`, зачекати 2 с, `timer stop`, `timer status` | Скінченний автомат Idle/Running/Paused, активний час без пауз, формування `timer_stopped` |
| 04:35–05:25 | `events`, `sync push` (помилка мережі) | Офлайн-журнал: 5 подій pending, спроба відправки не втрачає дані |
| 05:25–06:20 | `net on`, `sync push`, `events` | Пакетна відправка `accepted=5`, статуси synced, сервер створив тайм-сесію ESP32 |
| 06:20–07:00 | Вебконсоль: “Пристрої” (онлайн, налаштування) і “Час” (сесія ESP32); або `curl` `time-sessions` | Взаємодія IoT-клієнта із сервером, відображення в план/факт |
| 07:00–07:50 | Термінал: `make test`; показати `tests/test_core.cpp` і рисунки прецедентів/діяльності | 131/131 перевірок, підсумок і подяка |

## 4. Повна послідовність команд симулятора (для запису)

```bash
./build/calure_iot_sim
```

Далі в інтерактивному режимі:

```text
status
settings show
settings set brightness 999
settings set brightness 80
settings set work_minutes 50
settings set locale en
pair ВАШ_КОД "ESP32 Demo" esp32-demo-001
sync pull
tasks
select 1
net off
timer start
# почекати 2–3 секунди
timer pause
# почекати 1 секунду
timer resume
# почекати 2 секунди
timer stop
events
sync push
net on
sync push
events
status
```

Після `sync push` у виводі має бути `accepted=5 duplicate=0 rejected=0` та рядок
`timer_stopped ... accepted (session ...)`. У вебконсолі на вкладці “Пристрої”
пристрій буде позначено “Онлайн”, а на вкладці “Час” з’явиться сесія з
джерелом ESP32. Якщо потрібно перевірити через API:

```bash
curl -s "http://127.0.0.1:8000/api/v1/teams/$TEAM/time-sessions" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool | tail -20
```

## 5. Прошивка ESP32 (за наявності плати)

Показати файл `firmware/platformio.ini` і за потреби виконати:

```bash
cd firmware
pio run -t upload
pio device monitor -b 115200
```

Якщо фізичної плати немає, у відео достатньо показати код прошивки
(`calure_timer.ino`, `ble_service.cpp`, `ui_display.cpp`) і пояснити, що
переносне ядро та протокол перевірено host-симулятором і модульними тестами.
Не стверджуйте, що прошивка перевірена на платі, якщо ви її не запускали.

## 6. Готовий опис для YouTube

```text
Дмитрієв Вадим, ПЗПІ-24-5, ЛР№4 – Розробка IoT-клієнта Calure для ESP32.

У відео демонструються архітектура IoT-клієнта на спільному переносному ядрі
C++17, валідація налаштувань, підключення пристрою за одноразовим кодом,
отримання задач і налаштувань із сервера, скінченний автомат таймера з паузою,
робота в офлайн-режимі з журналом подій, пакетна синхронізація HTTPS та
ідемпотентна обробка подій на сервері, створення тайм-сесії ESP32. Модульні
тести: 131/131 перевірок. Посилання на код:
https://github.com/NureDmytriievVadym/ark-pzpi-24-5-dmytriiev-vadym/tree/main/Lab4

00:00 Вступ і мета роботи
00:35 Будова IoT-клієнта та апаратна частина
01:25 Налаштування пристрою та валідація
02:25 Підключення, задачі й рекомендована задача
03:25 Таймер: старт, пауза, продовження, стоп
04:35 Офлайн-журнал і невдала синхронізація
05:25 Синхронізація з сервером і тайм-сесія ESP32
06:20 Перевірка в сервері та вебконсолі
07:00 Модульні тести й висновки

#Calure #ESP32 #IoT #Cpp #Refactoring #Embedded
```

## 7. Чекліст після запису

- [ ] У відео показано валідацію налаштувань, офлайн-журнал і успішну синхронізацію.
- [ ] На екрані видно створену тайм-сесію ESP32 на сервері.
- [ ] Відео завантажено на YouTube з українською мовою відео та субтитрів.
- [ ] Реальне посилання й таймкоди вставлено в Додаток А звіту ЛР4, PDF оновлено й завантажено на `dl.nure.ua`.
