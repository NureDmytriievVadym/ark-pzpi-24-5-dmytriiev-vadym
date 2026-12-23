# Calure IoT timer client (Lab 4)

Програмне забезпечення IoT-клієнта Calure для ESP32, який запускається в
емуляторі **Wokwi** (або на фізичній платі ESP32 DevKit). Бізнес-логіка
(оцінювання пріоритету задач, вибір найближчого дедлайну, стан таймера,
налаштування, офлайн-журнал подій, JSON-протокол) винесена в переносний
C++17-модуль `firmware/calure_timer/calure_core.{hpp,cpp}` і компілюється як для
ESP32, так і для Linux.

## Склад

- `firmware/calure_timer/` – прошивка ESP32 (Arduino framework, PlatformIO):
  - `calure_timer.ino` – головний цикл, команди Serial/BLE, енкодер, кнопка,
    періодична синхронізація;
  - `calure_core.*`, `json.*` – переносна бізнес-логіка та JSON без зовнішніх залежностей;
  - `config_store.*` – збереження налаштувань, Wi-Fi, сервера й токена в NVS (`Preferences`);
  - `journal_store.*` – офлайн-журнал і кеш задач у `LittleFS`;
  - `http_transport.*` – HTTP/HTTPS-клієнт (`WiFiClient`/`WiFiClientSecure` + `HTTPClient`);
  - `serial_console.*` – читання команд із Serial Monitor (основний канал у Wokwi);
  - `ble_service.*` – BLE-сервіс команд і статусу (лише для фізичної плати; Wokwi не емулює Bluetooth);
  - `ui_display.*` – дисплей SSD1306 128×64;
  - `board_config.h` – розпіновка, параметри Wokwi-GUEST і сервера за замовчуванням.
- `firmware/platformio.ini` – середовища PlatformIO:
  - `wokwi` – збірка для емулятора (`-DCALURE_WOKWI=1`, `huge_app.csv`, merge повного образу);
  - `esp32dev` – збірка для фізичної плати з BLE.
- `firmware/merge_firmware.py` – post-build скрипт, який об'єднує bootloader,
  таблицю розділів і застосунок у `.pio/build/wokwi/firmware.merged.bin`.
- `diagram.json` – схема Wokwi: ESP32 DevKit C V4, SSD1306, KY-040, кнопка, п'єзодинамік.
- `wokwi.toml` – конфігурація Wokwi (шляхи до `firmware.merged.bin` та ELF).
- `simulator/` – допоміжний host-стенд `calure_iot_sim` на тому самому ядрі:
  використовується для автоматичних протокольних тестів (`scripts/e2e_iot.py`)
  і наскрізної демонстрації ЛР5; основна демонстрація ЛР4 – у Wokwi.
- `tests/test_core.cpp` – 131 перевірка модульних тестів C++17.
- `scripts/e2e_iot.py` – автоматичний наскрізний тест протоколу “host-стенд ↔ сервер”.
- `docs/` – звіт, діаграми прецедентів і діяльності, результати тестів.

## Схема Wokwi

| Частина Wokwi | Підключення | Призначення |
|---|---|---|
| `board-esp32-devkit-c-v4` | USB; Wi-Fi `Wokwi-GUEST` | Обчислення, мережа, Serial Monitor |
| `board-ssd1306` (0x3C) | SDA – GPIO21, SCL – GPIO22 | Час, задача, дедлайн, стан зв'язку |
| `wokwi-ky-040` | CLK – GPIO32, DT – GPIO33 | Навігація списком задач |
| `wokwi-pushbutton` (key `B`) | GPIO27 на GND, `INPUT_PULLUP` | Коротке – старт/пауза/продовження, подвійне – STOP, довге – синхронізація |
| `wokwi-buzzer` | «+» – GPIO25, «−» – GND | Звукове підтвердження завершення сесії |

На фізичній платі використовуються ті самі GPIO та окремий п'єзодинамік.
Wokwi не емулює Bluetooth, тому в середовищі `wokwi` налаштування й команди
передаються через Serial Monitor; на фізичній платі (`esp32dev`) додатково
працює BLE-сервіс із тими самими командами.

## Запуск у Wokwi (основний спосіб)

### 1. Сервер Calure

Потрібен запущений сервер лабораторної роботи №3 на `http://127.0.0.1:8000`
(наприклад, `uvicorn app.main:app --port 8000` у каталозі ЛР3 або локальний
стек ЛР5). Демонстраційний власник: `vadym@calure.local` / `password123`.

### 2. Збірка прошивки для Wokwi

Потрібен PlatformIO Core (або PlatformIO IDE). Версія платформи закріплена
`espressif32@6.13.0`, бо класичний BLE API працює саме з Arduino core 2.x.

```bash
cd firmware
pio run -e wokwi
```

Скрипт `merge_firmware.py` створює повний образ
`firmware/.pio/build/wokwi/firmware.merged.bin`, на який посилається `wokwi.toml`.
Повний образ потрібен, щоб таблиця розділів `huge_app` із розділом LittleFS
збігалася з реальною платою. З кореня проєкту також працює `make wokwi`.

### 3. Симуляція

**Варіант А (рекомендовано): Wokwi for VS Code.**

1. Відкрити каталог `pzpi-24-5-dmytriiev-vadym-lab4` у VS Code з розширенням
   Wokwi for VS Code.
2. Увімкнути приватний IoT Gateway (`F1` → Enable Private Wokwi IoT Gateway):
   він дозволяє ESP32 звертатися до `http://host.wokwi.internal:8000`
   (локальний сервер Calure). Це значення вже типове для збірки `wokwi`.
3. `F1` → **Wokwi: Start Simulator** (прошивка вже зібрана).

**Варіант Б: wokwi.com + публічний тунель.**

1. Створити ESP32-проєкт на <https://wokwi.com>, вставити вміст `diagram.json`
   і завантажити `firmware/.pio/build/wokwi/firmware.merged.bin` як custom
   firmware (у редакторі коду `F1` → Upload Firmware and Start Simulation).
2. Публічний gateway Wokwi не бачить `localhost`. Опублікувати локальний сервер
   тунелем, наприклад Serveo: `ssh -R 80:localhost:8000 serveo.net` (анонімний
   тунель діє 10 хвилин) або `cloudflared tunnel --url http://127.0.0.1:8000`.
   У Serial Monitor виконати `SERVER http://<отримана-адреса>` або
   `SERVER https://<отримана-адреса>`.
3. У навчальній збірці `kAllowInsecureTls = true` (сертифікат TLS не
   перевіряється); для промислового використання слід вимкнути цю опцію й
   задати кореневий сертифікат. Якщо TLS-рукостискання через публічний gateway
   скидається (`MBEDTLS_ERR_NET_CONN_RESET`, -80), використайте `http://`-адресу
   тунелю або TLS-сумісний вузол. Для тривалого запису краще зареєстрований
   тунель чи приватний Wokwi IoT Gateway у VS Code.

### 4. Демонстраційний сеанс у Serial Monitor

Після старту прошивка підключається до `Wokwi-GUEST`, синхронізує час через
NTP і виводить довідку команд. Код підключення створюється у вебконсолі Calure
(розділ «Пристрої» → «Згенерувати код») або запитом
`POST /api/v1/teams/{id}/devices/pairing-codes`.

```text
PAIR ABC123XY Wokwi Desk Timer
TASKS
SELECT 1
NET OFF
TIMER START
# 2-3 секунди
TIMER PAUSE
TIMER RESUME
TIMER STOP
EVENTS
SYNC PUSH
NET ON
SYNC PUSH
EVENTS
SYNC PULL
STATUS
```

Очікувані моменти:

- `PAIR` створює пристрій на сервері, зберігає токен у NVS (на сервері – лише
  SHA-256-хеш токена) і виконує повну синхронізацію;
- `NET OFF` переводить транспорт у офлайн-режим: таймер і журнал працюють,
  `SYNC PUSH` повертає `network error` і `events remain pending=5`;
- `NET ON` + `SYNC PUSH` повертає `events sync: accepted=5 duplicate=0 rejected=0`;
- `EVENTS` показує статуси подій, `TASKS` – оцінки пріоритету й дедлайни;
- на сервері з'являється тайм-сесія з джерелом `esp32`, врахована в аналітиці
  план/факт, а пристрій стає онлайн у вебконсолі.

Кнопка GPIO27: коротке натискання – старт/пауза/продовження, подвійне коротке
натискання (інтервал до 350 мс) – завершення сесії `STOP` із подією
`timer_stopped`, довге (≥1,2 с) – синхронізація. Енкодер GPIO32/GPIO33 перемикає задачі. На дисплеї SSD1306
відображаються час, задача, найближчий дедлайн, стан Wi-Fi/USB/підключення та
кількість pending-подій. Назви задач із кирилицею (UTF-8) виводяться власним
растровим шрифтом 8×8 із `cyrillic_font.h`; довгі назви обрізаються з `~`.

Примітка: якщо пристрій із таким самим серійним номером (MAC емульованого ESP32)
вже є на сервері, видаліть його у вебконсолі або використайте свіжу базу перед
повторним записом.

## Команди Serial Monitor

| Команда | Призначення |
|---|---|
| `HELP`, `STATUS`, `TASKS`, `EVENTS` | Довідка, стан пристрою, кеш задач, офлайн-журнал |
| `PAIR <code> [name]` | Підключити пристрій за одноразовим кодом |
| `WIFI <ssid>\|<password>` | Зберегти Wi-Fi і підключитися (для Wokwi типово `Wokwi-GUEST`) |
| `SERVER <url>` | Адреса сервера (наприклад `https://...trycloudflare.com`) |
| `SYNC [PULL\|PUSH]` | Heartbeat + відправка журналу + отримання задач і налаштувань |
| `NET ON\|OFF\|STATUS` | Програмний офлайн-режим для демонстрації в Wokwi |
| `SELECT <number\|id-prefix>`, `NEXT`, `PREV` | Вибір задачі |
| `START`, `PAUSE`, `RESUME`, `STOP` або `TIMER START\|PAUSE\|RESUME\|STOP\|STATUS` | Керування таймером |
| `SET key=value;key2=value2` | Змінити налаштування з локальною валідацією |
| `SETTINGS [SHOW\|RESET]` | Показати або скинути налаштування |
| `PRUNE` | Прибрати синхронізовані події з журналу |

## Фізична плата ESP32 DevKit

```bash
cd firmware
pio run -e esp32dev -t upload
pio device monitor -b 115200
```

Прошивка збирається з BLE-сервісом (характеристики `6e400002-...` для статусу
та `6e400003-...` для команд) і тими самими командами, що й Serial Monitor.
Типові параметри для плати: `kDefaultServerUrl = http://192.168.1.100:8000`,
Wi-Fi задається командою `WIFI`/BLE перед підключенням. Для промислового
використання слід встановити `kAllowInsecureTls = false` і передати кореневий
сертифікат у `Esp32HttpTransport`.

## Допоміжний host-стенд і тести

```bash
make test
```

Очікуваний результат: `131/131 checks passed. ALL TESTS PASSED`.

```bash
make simulator
export CALURE_SERVER_URL=http://127.0.0.1:8000
python3 scripts/e2e_iot.py
```

Очікуваний результат: `E2E IoT RESULT: PASS`. Host-стенд використовує той самий
переносний C++17-код, що й прошивка, і застосовується для швидкої автоматичної
перевірки протоколу та наскрізної демонстрації ЛР5; результати збережено в
`docs/test-report.txt` та `docs/e2e-output.txt`.
