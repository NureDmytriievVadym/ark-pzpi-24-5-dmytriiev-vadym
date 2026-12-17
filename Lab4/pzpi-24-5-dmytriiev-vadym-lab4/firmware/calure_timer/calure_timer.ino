/*
 * Calure ESP32 timer firmware (Lab 4).
 *
 * Hardware: ESP32 DevKit, SSD1306 I2C display, rotary encoder, start/pause
 * button with long-press sync, buzzer and built-in BLE.
 * The portable business logic lives in calure_core.{hpp,cpp} and is shared with
 * the host simulator used for automated tests and the defence demo.
 */

#include <Arduino.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <time.h>

#include <memory>
#include <string>
#include <vector>

#include "ble_service.h"
#include "board_config.h"
#include "calure_core.hpp"
#include "config_store.h"
#include "http_transport.h"
#include "journal_store.h"
#include "ui_display.h"

namespace {

struct CommandMessage {
    char text[192];
};

calure_fw::PersistedConfig gConfig;
calure_fw::ConfigStore gStore;
calure_fw::DisplayUi gDisplay;
calure_fw::BleService gBle;
std::unique_ptr<calure_fw::Esp32HttpTransport> gTransport;
calure::Timer gTimer;
calure::Journal gJournal;
std::vector<calure::TaskItem> gTasks;
QueueHandle_t gCommandQueue = nullptr;

std::string gEventPrefix;
unsigned long gLastDisplayMs = 0;
unsigned long gLastSyncMs = 0;
unsigned long gButtonDownAt = 0;
bool gButtonWasDown = false;
int gLastEncoderA = HIGH;
bool gNtpConfigured = false;

long long currentEpoch() {
    time_t now = time(nullptr);
    if (now > 1700000000) return static_cast<long long>(now);
    // Before NTP sync keep the timer monotonic relative to boot time.
    return 1700000000LL + static_cast<long long>(millis() / 1000);
}

std::string trimCopy(const std::string& text) {
    size_t start = 0;
    while (start < text.size() && isspace(static_cast<unsigned char>(text[start]))) ++start;
    size_t end = text.size();
    while (end > start && isspace(static_cast<unsigned char>(text[end - 1]))) --end;
    return text.substr(start, end - start);
}

std::string upperCopy(std::string text) {
    for (char& c : text) c = static_cast<char>(toupper(static_cast<unsigned char>(c)));
    return text;
}

std::string taskTitle(const std::string& taskId) {
    for (const auto& task : gTasks) {
        if (task.id == taskId) return task.title;
    }
    return taskId.empty() ? "" : ("task " + taskId.substr(0, 8));
}

void sendBleStatus() {
    const long long now = currentEpoch();
    calure::Json status = calure::Json::object();
    status.set("state", calure::Json(calure::timer_state_name(gTimer.state())));
    status.set("task", calure::Json(taskTitle(gTimer.selected_task())));
    status.set("elapsed", calure::Json(static_cast<long long>(gTimer.elapsed(now))));
    status.set("pending", calure::Json(static_cast<long long>(gJournal.pending_count())));
    status.set("wifi", calure::Json(WiFi.status() == WL_CONNECTED));
    status.set("paired", calure::Json(gConfig.paired));
    status.set("tasks", calure::Json(static_cast<long long>(gTasks.size())));
    gBle.notifyStatus(status.dump());
}

bool connectWifi() {
    if (WiFi.status() == WL_CONNECTED) return true;
    if (gConfig.wifi_ssid.empty()) return false;
    WiFi.mode(WIFI_STA);
    WiFi.begin(gConfig.wifi_ssid.c_str(), gConfig.wifi_password.c_str());
    for (int attempt = 0; attempt < 40 && WiFi.status() != WL_CONNECTED; ++attempt) {
        delay(250);
    }
    if (WiFi.status() == WL_CONNECTED && !gNtpConfigured) {
        configTime(0, 0, "pool.ntp.org", "time.google.com");
        gNtpConfigured = true;
    }
    return WiFi.status() == WL_CONNECTED;
}

void printHttpError(const char* context, const calure::HttpResponse& response) {
    if (!response.error.empty()) {
        Serial.printf("[%s] network error: %s\n", context, response.error.c_str());
    } else {
        Serial.printf("[%s] HTTP %ld: %.200s\n", context, response.status, response.body.c_str());
    }
}

bool enqueueEvent(const std::string& eventType, const std::string& taskId,
                  long long occurredAt, long long startedAt = 0,
                  long long endedAt = 0, int durationSeconds = 0) {
    calure::JournalEvent event;
    event.client_event_id = calure::make_client_event_id(gEventPrefix, occurredAt);
    event.event_type = eventType;
    event.task_id = taskId;
    event.occurred_at = occurredAt;
    event.started_at = startedAt;
    event.ended_at = endedAt;
    event.duration_seconds = durationSeconds;
    std::string error;
    if (!gJournal.enqueue(event, &error)) {
        Serial.printf("enqueue failed: %s\n", error.c_str());
        return false;
    }
    calure_fw::saveJournal(gJournal);
    Serial.printf("queued %s id=%s pending=%u\n", eventType.c_str(),
                  event.client_event_id.c_str(),
                  static_cast<unsigned int>(gJournal.pending_count()));
    return true;
}

void syncTasksAndSettings() {
    if (!gConfig.paired || !gTransport) return;
    calure::HttpResponse response =
        gTransport->request("GET", "/api/v1/iot/tasks", gConfig.device_token);
    if (!response.ok()) {
        printHttpError("tasks", response);
        return;
    }
    std::string error;
    calure::Json body = calure::Json::parse(response.body, &error);
    if (!error.empty() || !body.is_object()) return;
    const calure::Json* settingsValue = body.get("settings");
    if (settingsValue && settingsValue->is_object()) {
        calure::settings_from_json(*settingsValue, gConfig.settings);
        gStore.saveSettings(gConfig.settings);
    }
    gTasks.clear();
    const calure::Json* array = body.get("tasks");
    if (array && array->is_array()) {
        for (const calure::Json& item : array->items()) {
            calure::TaskItem task;
            if (calure::task_from_json(item, task)) gTasks.push_back(task);
        }
    }
    calure_fw::saveTasks(gTasks);
    Serial.printf("synced %u tasks\n", static_cast<unsigned int>(gTasks.size()));
}

void pushOfflineEvents() {
    if (!gConfig.paired || !gTransport) return;
    auto pending = gJournal.pending();
    if (pending.empty()) return;
    for (const auto& event : pending) gJournal.mark_attempt(event.client_event_id);
    calure::Json request = calure::events_request_json(pending);
    calure::HttpResponse response = gTransport->request(
        "POST", "/api/v1/iot/events", gConfig.device_token, request.dump());
    if (!response.transport_ok() || response.status != 200) {
        calure_fw::saveJournal(gJournal);
        printHttpError("events", response);
        return;
    }
    std::string error;
    calure::Json body = calure::Json::parse(response.body, &error);
    if (!error.empty() && body.is_object()) {
        std::string summary;
        gJournal.apply_sync_results(body, &summary);
        Serial.printf("events sync: %s\n", summary.c_str());
    }
    calure_fw::saveJournal(gJournal);
}

void sendHeartbeat() {
    if (!gConfig.paired || !gTransport) return;
    calure::Json payload = calure::Json::object();
    payload.set("firmware_version", calure::Json(kFirmwareVersion));
    payload.set("payload", calure::Json::object());
    calure::HttpResponse response = gTransport->request(
        "POST", "/api/v1/iot/heartbeat", gConfig.device_token, payload.dump());
    if (!response.ok()) {
        printHttpError("heartbeat", response);
        return;
    }
    std::string error;
    calure::Json body = calure::Json::parse(response.body, &error);
    if (error.empty() && body.is_object()) {
        const calure::Json* settingsValue = body.get("settings");
        if (settingsValue && settingsValue->is_object()) {
            calure::settings_from_json(*settingsValue, gConfig.settings);
            gStore.saveSettings(gConfig.settings);
        }
    }
}

void callbackAfterPair();

void fullSync() {
    if (!gConfig.paired) return;
    if (!connectWifi()) {
        Serial.println("WiFi is not connected; staying offline");
        return;
    }
    if (gTransport) gTransport->setBaseUrl(gConfig.server_url);
    sendHeartbeat();
    pushOfflineEvents();
    syncTasksAndSettings();
    sendBleStatus();
}

void pairDevice(const std::string& code) {
    if (!connectWifi()) {
        Serial.println("Connect WiFi first: WIFI <ssid>|<password>");
        gDisplay.showMessage("WiFi failed", "Configure via BLE");
        return;
    }
    if (gTransport) gTransport->setBaseUrl(gConfig.server_url);
    calure::Json payload = calure::Json::object();
    payload.set("pairing_code", calure::Json(upperCopy(trimCopy(code))));
    payload.set("name", calure::Json(gConfig.device_name));
    payload.set("serial_number", calure::Json(gConfig.serial_number));
    payload.set("firmware_version", calure::Json(kFirmwareVersion));
    calure::HttpResponse response =
        gTransport->request("POST", "/api/v1/iot/pair", "", payload.dump());
    if (!response.ok()) {
        printHttpError("pair", response);
        gDisplay.showMessage("Pairing failed", "Check code/server");
        return;
    }
    std::string error;
    calure::Json body = calure::Json::parse(response.body, &error);
    if (!error.empty() || !body.is_object()) return;
    gConfig.device_token = body.get_string("device_token");
    gConfig.device_id = body.get_string("device_id");
    gConfig.team_id = body.get_string("team_id");
    gConfig.device_name = body.get_string("name", gConfig.device_name);
    gConfig.paired = !gConfig.device_token.empty();
    const calure::Json* settingsValue = body.get("settings");
    if (settingsValue && settingsValue->is_object()) {
        calure::settings_from_json(*settingsValue, gConfig.settings);
    }
    gStore.save(gConfig);
    Serial.println("device paired");
    callbackAfterPair();
}

void callbackAfterPair() {
    fullSync();
    gDisplay.showMessage("Paired", gConfig.device_name);
}

void applySettingPairs(const std::string& payload) {
    calure::DeviceSettings candidate = gConfig.settings;
    size_t start = 0;
    while (start < payload.size()) {
        size_t end = payload.find(';', start);
        if (end == std::string::npos) end = payload.size();
        std::string pair = trimCopy(payload.substr(start, end - start));
        start = end + 1;
        size_t eq = pair.find('=');
        if (eq == std::string::npos) continue;
        std::string key = trimCopy(pair.substr(0, eq));
        std::string value = trimCopy(pair.substr(eq + 1));
        if (key == "locale") candidate.locale = value;
        else if (key == "timezone") candidate.timezone = value;
        else if (key == "utc_offset_minutes") candidate.utc_offset_minutes = atoi(value.c_str());
        else if (key == "brightness") candidate.brightness = atoi(value.c_str());
        else if (key == "work_minutes") candidate.work_minutes = atoi(value.c_str());
        else if (key == "break_minutes") candidate.break_minutes = atoi(value.c_str());
        else if (key == "sync_interval_seconds") candidate.sync_interval_seconds = atoi(value.c_str());
        else if (key == "display_timeout_seconds") candidate.display_timeout_seconds = atoi(value.c_str());
        else if (key == "buzzer") candidate.buzzer = (value == "1" || value == "true" || value == "on");
    }
    std::string error;
    if (!calure::validate_settings(candidate, error)) {
        Serial.printf("settings rejected: %s\n", error.c_str());
        gDisplay.showMessage("Settings error", error);
        return;
    }
    gConfig.settings = candidate;
    gStore.saveSettings(gConfig.settings);
    Serial.println("settings updated");
    sendBleStatus();
}

void selectByDelta(int delta) {
    std::vector<calure::TaskItem> active;
    auto sorted = calure::sort_tasks_by_urgency(gTasks, currentEpoch());
    for (const auto& task : sorted) {
        if (!calure::is_task_done(task)) active.push_back(task);
    }
    if (active.empty()) {
        gDisplay.showMessage("No tasks", "Sync first");
        return;
    }
    int currentIndex = -1;
    for (size_t i = 0; i < active.size(); ++i) {
        if (active[i].id == gTimer.selected_task()) {
            currentIndex = static_cast<int>(i);
            break;
        }
    }
    int nextIndex;
    if (currentIndex < 0) {
        nextIndex = delta >= 0 ? 0 : static_cast<int>(active.size()) - 1;
    } else {
        nextIndex = (currentIndex + delta + static_cast<int>(active.size())) %
                    static_cast<int>(active.size());
    }
    std::string error;
    if (!gTimer.select_task(active[nextIndex].id, error)) {
        gDisplay.showMessage("Stop timer first", "");
        return;
    }
    enqueueEvent("task_selected", active[nextIndex].id, currentEpoch());
    gDisplay.showMessage("Task selected", active[nextIndex].title);
}

void toggleTimer() {
    const long long now = currentEpoch();
    std::string error;
    if (gTimer.state() == calure::TimerState::Idle) {
        if (gTimer.selected_task().empty()) {
            auto sorted = calure::sort_tasks_by_urgency(gTasks, now);
            for (const auto& task : sorted) {
                if (!calure::is_task_done(task)) {
                    gTimer.select_task(task.id, error);
                    break;
                }
            }
        }
        if (gTimer.start(now, error)) {
            enqueueEvent("timer_started", gTimer.selected_task(), now);
        } else {
            gDisplay.showMessage("Timer error", error);
        }
    } else if (gTimer.state() == calure::TimerState::Running) {
        if (gTimer.pause(now, error)) {
            enqueueEvent("timer_paused", gTimer.selected_task(), now);
        }
    } else {
        if (gTimer.resume(now, error)) {
            enqueueEvent("timer_resumed", gTimer.selected_task(), now);
        }
    }
    sendBleStatus();
}

void stopTimer() {
    const long long now = currentEpoch();
    std::string taskId = gTimer.selected_task();
    calure::TimerStopResult result = gTimer.stop(now);
    if (!result.ok) {
        gDisplay.showMessage("Timer error", result.error);
        return;
    }
    enqueueEvent("timer_stopped", taskId, result.ended_at,
                 result.started_at, result.ended_at, result.duration_seconds);
    Serial.printf("session stopped: %d seconds\n", result.duration_seconds);
    if (gConfig.settings.buzzer) {
        tone(kBuzzerPin, 1800, 120);
    }
    sendBleStatus();
}

void handleCommand(const std::string& raw) {
    std::string line = trimCopy(raw);
    if (line.empty()) return;
    std::string keyword;
    std::string rest;
    size_t space = line.find(' ');
    if (space == std::string::npos) {
        keyword = upperCopy(line);
    } else {
        keyword = upperCopy(line.substr(0, space));
        rest = trimCopy(line.substr(space + 1));
    }
    const long long now = currentEpoch();
    if (keyword == "START") {
        std::string error;
        if (gTimer.start(now, error)) {
            enqueueEvent("timer_started", gTimer.selected_task(), now);
        } else {
            gDisplay.showMessage("Timer error", error);
        }
    } else if (keyword == "PAUSE") {
        std::string error;
        if (gTimer.pause(now, error)) enqueueEvent("timer_paused", gTimer.selected_task(), now);
    } else if (keyword == "RESUME") {
        std::string error;
        if (gTimer.resume(now, error)) enqueueEvent("timer_resumed", gTimer.selected_task(), now);
    } else if (keyword == "STOP") {
        stopTimer();
    } else if (keyword == "SYNC") {
        fullSync();
    } else if (keyword == "NEXT") {
        selectByDelta(1);
    } else if (keyword == "PREV") {
        selectByDelta(-1);
    } else if (keyword == "SET") {
        applySettingPairs(rest);
    } else if (keyword == "PAIR") {
        pairDevice(rest);
    } else if (keyword == "WIFI") {
        size_t bar = rest.find('|');
        if (bar != std::string::npos) {
            gConfig.wifi_ssid = rest.substr(0, bar);
            gConfig.wifi_password = rest.substr(bar + 1);
            gStore.saveWifi(gConfig.wifi_ssid, gConfig.wifi_password);
            connectWifi();
            sendBleStatus();
        }
    } else if (keyword == "SERVER") {
        gConfig.server_url = rest;
        gStore.saveServerUrl(gConfig.server_url);
        if (gTransport) gTransport->setBaseUrl(gConfig.server_url);
    } else if (keyword == "STATUS") {
        sendBleStatus();
    }
    gLastDisplayMs = 0;
}

void handleButton() {
    bool down = digitalRead(kButtonPin) == LOW;
    if (down && !gButtonWasDown) {
        gButtonDownAt = millis();
        gButtonWasDown = true;
    } else if (!down && gButtonWasDown) {
        gButtonWasDown = false;
        unsigned long held = millis() - gButtonDownAt;
        if (held >= kLongPressMs) {
            gDisplay.showMessage("Syncing...", "");
            fullSync();
        } else if (held >= kDebounceMs) {
            toggleTimer();
        }
        gLastDisplayMs = 0;
    }
}

void handleEncoder() {
    int currentA = digitalRead(kEncoderPinA);
    if (currentA != gLastEncoderA && currentA == LOW) {
        int currentB = digitalRead(kEncoderPinB);
        if (currentB != currentA) {
            selectByDelta(1);
        } else {
            selectByDelta(-1);
        }
        gLastDisplayMs = 0;
    }
    gLastEncoderA = currentA;
}

void refreshDisplay() {
    const long long now = currentEpoch();
    const calure::TaskItem* deadline = calure::nearest_deadline_task(gTasks, now);
    gDisplay.render(gConfig.settings, gTimer, taskTitle(gTimer.selected_task()),
                    deadline, now, WiFi.status() == WL_CONNECTED, gBle.isConnected(),
                    gConfig.paired, gJournal.pending_count());
}

}  // namespace

void setup() {
    Serial.begin(115200);
    delay(200);
    Serial.println("Calure ESP32 timer starting");

    LittleFS.begin(true);
    gStore.begin();
    gConfig.settings = calure::DeviceSettings();
    uint64_t mac = ESP.getEfuseMac();
    char serial[32];
    snprintf(serial, sizeof(serial), "esp32-%04x%04x",
             static_cast<unsigned int>((mac >> 32) & 0xFFFF),
             static_cast<unsigned int>(mac & 0xFFFF));
    gConfig.serial_number = serial;
    gConfig.device_name = std::string("CalureTimer-") + serial;
    gConfig.server_url = kDefaultServerUrl;
    gStore.load(gConfig);
    if (gConfig.serial_number.empty()) gConfig.serial_number = serial;

    gEventPrefix = "esp32-" + gConfig.serial_number;
    gTransport.reset(new calure_fw::Esp32HttpTransport(
        gConfig.server_url, kAllowInsecureTls));
    gDisplay.begin();
    calure_fw::loadJournal(gJournal);
    calure_fw::loadTasks(gTasks);

    pinMode(kButtonPin, INPUT_PULLUP);
    pinMode(kEncoderPinA, INPUT_PULLUP);
    pinMode(kEncoderPinB, INPUT_PULLUP);
    pinMode(kBuzzerPin, OUTPUT);
    gLastEncoderA = digitalRead(kEncoderPinA);

    gCommandQueue = xQueueCreate(8, sizeof(CommandMessage));
    gBle.setCommandHandler([](const std::string& command) {
        CommandMessage message{};
        strncpy(message.text, command.c_str(), sizeof(message.text) - 1);
        if (gCommandQueue != nullptr) {
            xQueueSend(gCommandQueue, &message, 0);
        }
    });
    gBle.begin(gConfig.device_name);

    if (!gConfig.wifi_ssid.empty()) {
        connectWifi();
    }
    gDisplay.showMessage("Calure Timer", gConfig.paired ? "Paired" : "Use BLE to pair");
    if (gConfig.paired) {
        fullSync();
    }
    gLastSyncMs = millis();
    gLastDisplayMs = 0;
}

void loop() {
    CommandMessage message{};
    while (gCommandQueue != nullptr &&
           xQueueReceive(gCommandQueue, &message, 0) == pdTRUE) {
        handleCommand(std::string(message.text));
    }
    handleButton();
    handleEncoder();

    const unsigned long nowMs = millis();
    if (nowMs - gLastDisplayMs >= kDisplayRefreshMs) {
        gLastDisplayMs = nowMs;
        refreshDisplay();
    }
    const unsigned long syncIntervalMs =
        static_cast<unsigned long>(gConfig.settings.sync_interval_seconds) * 1000UL;
    if (gConfig.paired && nowMs - gLastSyncMs >= syncIntervalMs) {
        gLastSyncMs = nowMs;
        fullSync();
    }
    delay(10);
}
