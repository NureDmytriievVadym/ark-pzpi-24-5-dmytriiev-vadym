# Calure IoT timer client (Lab 4)

Програмне забезпечення IoT-клієнта Calure для ESP32 та його host-симулятор.
Бізнес-логіка (оцінювання пріоритету задач, вибір найближчого дедлайну, стан
таймера, налаштування, офлайн-журнал подій, JSON-протокол) винесена в переносний
C++17-модуль `firmware/calure_timer/calure_core.{hpp,cpp}` і компілюється як для
ESP32, так і для Linux.

## Склад

- `firmware/calure_timer/` – прошивка ESP32 (Arduino framework):
  - `calure_timer.ino` – головний цикл, енкодер, кнопка, періодична синхронізація;
  - `calure_core.*`, `json.*` – переносна бізнес-логіка та JSON без зовнішніх залежностей;
  - `config_store.*` – збереження налаштувань, Wi-Fi, сервера й токена в NVS (`Preferences`);
  - `journal_store.*` – офлайн-журнал і кеш задач у `LittleFS`;
  - `http_transport.*` – HTTPS-клієнт (`WiFiClientSecure` + `HTTPClient`);
  - `ble_service.*` – BLE-сервіс налаштування та команд;
  - `ui_display.*` – дисплей SSD1306 128×64;
  - `board_config.h` – розпіновка ESP32 DevKit.
- `firmware/platformio.ini` – конфігурація PlatformIO для плати `esp32dev`.
- `simulator/` – host-симулятор `calure_iot_sim`, який використовує те саме ядро
  й звертається до сервера Calure (лабораторна робота №3) через `curl`.
- `tests/test_core.cpp` – 131 перевірка модульних тестів C++17.
- `scripts/e2e_iot.py` – наскрізний тест “симулятор ↔ сервер” (Python 3, stdlib).
- `docs/` – звіт, діаграми прецедентів і діяльності, результати тестів.

## Апаратна частина

- ESP32 DevKit (Wi-Fi 2,4 ГГц, BLE 4.2+);
- SSD1306 I2C 128×64 (SDA – GPIO21, SCL – GPIO22, адреса 0x3C);
- енкодер KY-040 (A – GPIO32, B – GPIO33);
- кнопка з підтяжкою (GPIO27, активний рівень LOW): коротке натискання –
  старт/пауза/продовження, довге (≥1,2 с) – синхронізація;
- п’єзодинамік (GPIO25);
- живлення 5 В USB.

## Збірка та прошивання ESP32

```bash
cd firmware
pip install platformio
pio run -t upload
pio device monitor -b 115200
```

Після першого запуску пристрій рекламує BLE-сервіс `CalureTimer-esp32-...`.
Налаштування виконуються записом текстових команд у характеристику
`6e400003-b5a3-f393-e0a9-e50e24dcca9e` (статус читається/сповіщається через
`6e400002-...`):

| Команда | Призначення |
|---|---|
| `WIFI <ssid>\|<password>` | Зберегти Wi-Fi і підключитися |
| `SERVER <url>` | Адреса сервера, наприклад `http://192.168.1.10:8000` |
| `PAIR <code>` | Підключити пристрій за одноразовим кодом із вебконсолі |
| `SET brightness=80;work_minutes=50;locale=en` | Змінити й зберегти налаштування |
| `NEXT`, `PREV` | Вибрати іншу задачу |
| `START`, `PAUSE`, `RESUME`, `STOP` | Керування таймером |
| `SYNC` | Heartbeat, відправка журналу, отримання задач і налаштувань |
| `STATUS` | Надіслати JSON-статус у notify-характеристику |

Для локального стенда з самопідписаним HTTPS у `board_config.h` передбачено
`kAllowInsecureTls = true`; для промислового використання слід встановити
`false` і передати кореневий сертифікат у `Esp32HttpTransport`.

## Host-симулятор (без плати)

```bash
make simulator
export CALURE_SERVER_URL=http://127.0.0.1:8000
export CALURE_IOT_HOME=/tmp/calure_iot_demo
./build/calure_iot_sim
```

Приклад сеансу:

```text
calure-iot> pair ABC123XY "ESP32 Desk Timer" esp32-sim-001
calure-iot> sync pull
calure-iot> tasks
calure-iot> select 1
calure-iot> net off
calure-iot> timer start
calure-iot> timer pause
calure-iot> timer resume
calure-iot> timer stop
calure-iot> events
calure-iot> net on
calure-iot> sync push
calure-iot> events
```

Код підключення створює власник або адміністратор команди в розділі “Пристрої”
вебконсолі або запитом `POST /api/v1/teams/{id}/devices/pairing-codes`.

## Тести

```bash
make test
```

Очікуваний результат: `131/131 checks passed. ALL TESTS PASSED`.

Наскрізний тест із запущеним сервером Calure:

```bash
make simulator
python3 scripts/e2e_iot.py
```

Очікуваний результат: `E2E IoT RESULT: PASS`. Результати збережено в
`docs/test-report.txt` та `docs/e2e-output.txt`.
