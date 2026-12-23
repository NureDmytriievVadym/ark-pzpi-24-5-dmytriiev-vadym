/*
 * Calure ESP32 timer firmware (Lab 4).
 *
 * Primary demo target: Wokwi ESP32 simulator (PlatformIO env:wokwi, -DCALURE_WOKWI=1).
 * The same portable core also builds for a physical ESP32 DevKit (env:esp32dev).
 * In Wokwi the Serial Monitor is the command/settings channel because Wokwi does
 * not emulate Bluetooth; the hardware build additionally exposes the BLE service.
 */

#include <Arduino.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <time.h>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

#include "board_config.h"
#include "calure_core.hpp"
#include "config_store.h"
#include "http_transport.h"
#include "journal_store.h"
#include "serial_console.h"
#include "ui_display.h"

#ifndef CALURE_WOKWI
#include "ble_service.h"
#endif

namespace {

constexpr size_t kCommandBufferSize = 256;

struct CommandMessage {
    char text[kCommandBufferSize];
};

calure_fw::PersistedConfig gConfig;
calure_fw::ConfigStore gStore;
calure_fw::DisplayUi gDisplay;
calure_fw::SerialConsole gConsole;
#ifndef CALURE_WOKWI
calure_fw::BleService gBle;
#endif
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
bool gShortClickPending = false;
unsigned long gShortClickPendingAt = 0;
bool gSecondClick = false;
bool gNetworkOffline = false;
int gLastEncoderA = HIGH;
bool gNtpConfigured = false;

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

bool clockSynced() {
    return static_cast<long long>(time(nullptr)) > 1700000000LL;
}

long long currentEpoch() {
    if (clockSynced()) return static_cast<long long>(time(nullptr));
    // Before the first NTP sync keep the timer monotonic relative to boot time.
    return 1700000000LL + static_cast<long long>(millis() / 1000);
}

std::string maskToken(const std::string& token) {
    if (token.empty()) return "(none)";
    if (token.size() <= 12) return "****";
    return token.substr(0, 8) + "...";
}

std::string taskTitle(const std::string& taskId) {
    for (const auto& task : gTasks) {
        if (task.id == taskId) return task.title;
    }
    return taskId.empty() ? "" : ("task " + taskId.substr(0, 8));
}

void printSettings() {
    const calure::DeviceSettings& s = gConfig.settings;
    Serial.printf(
        "settings: locale=%s timezone=%s utc_offset_minutes=%d brightness=%d "
        "work_minutes=%d break_minutes=%d sync_interval_seconds=%d "
        "display_timeout_seconds=%d buzzer=%s\n",
        s.locale.c_str(), s.timezone.c_str(), s.utc_offset_minutes, s.brightness,
        s.work_minutes, s.break_minutes, s.sync_interval_seconds,
        s.display_timeout_seconds, s.buzzer ? "true" : "false");
}

void printHelp() {
    Serial.println("Commands:");
    Serial.println("  HELP | STATUS | TASKS | EVENTS");
    Serial.println("  PAIR <code> [name]         pair device with a Calure pairing code");
    Serial.println("  WIFI <ssid>|<password>     save WiFi credentials and connect");
    Serial.println("  SERVER <url>               set Calure server base URL");
    Serial.println("  SYNC [PULL|PUSH]           heartbeat + push journal + pull tasks");
    Serial.println("  NET ON|OFF|STATUS          toggle offline demo mode");
    Serial.println("  SELECT <number|id-prefix>  select task from cached urgency list");
    Serial.println("  NEXT | PREV                rotate selected task");
    Serial.println("  START | PAUSE | RESUME | STOP");
    Serial.println("  TIMER START|PAUSE|RESUME|STOP|STATUS");
    Serial.println("  SET key=value;key2=value2  change settings (validated)");
    Serial.println("  SETTINGS [SHOW|RESET]      print or reset device settings");
    Serial.println("  PRUNE                      remove already synced journal events");
    Serial.println("  Button: short=start/pause/resume, double=stop, long=sync");
}

bool bleConnected() {
#ifndef CALURE_WOKWI
    return gBle.isConnected();
#else
    return false;
#endif
}

void printStatus() {
    const long long now = currentEpoch();
    String ip = WiFi.localIP().toString();
    Serial.println("Calure IoT status");
#ifdef CALURE_WOKWI
    Serial.printf("  firmware: %s (Wokwi ESP32 simulator, Serial console)\n", kFirmwareVersion);
#else
    Serial.printf("  firmware: %s (ESP32 DevKit, BLE + Serial console)\n", kFirmwareVersion);
#endif
    Serial.printf("  server: %s\n", gConfig.server_url.c_str());
    Serial.printf("  network: wifi=%s offline-demo=%s ip=%s\n",
                  WiFi.status() == WL_CONNECTED ? "connected" : "disconnected",
                  gNetworkOffline ? "ON" : "off", ip.c_str());
    Serial.printf("  paired: %s", gConfig.paired ? "yes" : "no");
    if (gConfig.paired) {
        Serial.printf(" | device=%s | serial=%s | team=%s | token=%s",
                      gConfig.device_name.c_str(), gConfig.serial_number.c_str(),
                      gConfig.team_id.substr(0, 8).c_str(),
                      maskToken(gConfig.device_token).c_str());
    }
    Serial.println();
    Serial.printf("  tasks cached=%u | journal total=%u pending=%u\n",
                  static_cast<unsigned int>(gTasks.size()),
                  static_cast<unsigned int>(gJournal.size()),
                  static_cast<unsigned int>(gJournal.pending_count()));
    Serial.printf("  timer: %s | task=%s | elapsed=%s\n",
                  calure::timer_state_name(gTimer.state()),
                  gTimer.selected_task().empty()
                      ? "(none)"
                      : taskTitle(gTimer.selected_task()).c_str(),
                  calure::format_duration(gTimer.elapsed(now)).c_str());
    printSettings();
}

void printTasks() {
    if (gTasks.empty()) {
        Serial.println("no cached tasks; run SYNC first");
        return;
    }
    const long long now = currentEpoch();
    auto sorted = calure::sort_tasks_by_urgency(gTasks, now);
    const calure::TaskItem* recommended = calure::recommended_task(gTasks, now);
    Serial.printf("tasks: %u cached (sorted by urgency score)\n",
                  static_cast<unsigned int>(gTasks.size()));
    for (size_t i = 0; i < sorted.size(); ++i) {
        const calure::TaskItem& task = sorted[i];
        bool isRecommended = recommended && recommended->id == task.id;
        Serial.printf("  %u. %s%s [%s, %s, score %.1f]",
                      static_cast<unsigned int>(i + 1), isRecommended ? "* " : "",
                      task.title.c_str(), task.status.c_str(), task.priority.c_str(),
                      calure::task_score(task, now));
        if (task.has_due) {
            Serial.printf(" due %s%s",
                          calure::format_local_datetime(task.due_epoch,
                                                        gConfig.settings.utc_offset_minutes)
                              .c_str(),
                          (task.due_epoch < now && !calure::is_task_done(task)) ? " OVERDUE"
                                                                                 : "");
        } else {
            Serial.print(" no deadline");
        }
        if (gTimer.selected_task() == task.id) Serial.print(" <selected>");
        if (calure::is_task_done(task)) Serial.print(" [done]");
        Serial.println();
    }
}

void printEvents() {
    auto events = gJournal.all();
    if (events.empty()) {
        Serial.println("journal is empty");
        return;
    }
    Serial.printf("journal: %u events, %u pending\n", static_cast<unsigned int>(events.size()),
                  static_cast<unsigned int>(gJournal.pending_count()));
    for (size_t i = 0; i < events.size(); ++i) {
        const calure::JournalEvent& event = events[i];
        std::string status = event.synced ? "synced" : (event.rejected ? "rejected" : "pending");
        Serial.printf("  %u. %s | %s | task=%s | at %s | %s | attempts=%d",
                      static_cast<unsigned int>(i + 1), event.event_type.c_str(),
                      event.client_event_id.c_str(),
                      event.task_id.empty() ? "-" : event.task_id.substr(0, 8).c_str(),
                      calure::format_local_datetime(event.occurred_at,
                                                    gConfig.settings.utc_offset_minutes)
                          .c_str(),
                      status.c_str(), event.attempts);
        if (event.event_type == "timer_stopped") {
            Serial.printf(" | duration=%s (%ds)",
                          calure::format_duration(event.duration_seconds).c_str(),
                          event.duration_seconds);
        }
        if (!event.last_error.empty()) Serial.printf(" | error=%s", event.last_error.c_str());
        Serial.println();
    }
}

void printTimerStatus() {
    const long long now = currentEpoch();
    Serial.printf("timer: %s | task=%s | elapsed=%s | pending=%u\n",
                  calure::timer_state_name(gTimer.state()),
                  gTimer.selected_task().empty()
                      ? "(none)"
                      : taskTitle(gTimer.selected_task()).c_str(),
                  calure::format_duration(gTimer.elapsed(now)).c_str(),
                  static_cast<unsigned int>(gJournal.pending_count()));
}

void sendBleStatus() {
#ifndef CALURE_WOKWI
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
#endif
}

bool networkOnline() {
    return !gNetworkOffline && WiFi.status() == WL_CONNECTED;
}

bool connectWifi() {
    if (WiFi.status() == WL_CONNECTED) return true;
    if (gConfig.wifi_ssid.empty()) {
        Serial.println("WiFi SSID is not configured (use WIFI <ssid>|<password>)");
        return false;
    }
    WiFi.mode(WIFI_STA);
#ifdef CALURE_WOKWI
    WiFi.begin(gConfig.wifi_ssid.c_str(), gConfig.wifi_password.c_str(), kWifiChannel);
#else
    WiFi.begin(gConfig.wifi_ssid.c_str(), gConfig.wifi_password.c_str());
#endif
    for (int attempt = 0; attempt < 60 && WiFi.status() != WL_CONNECTED; ++attempt) {
        delay(250);
    }
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("WiFi connection failed");
        return false;
    }
    String ip = WiFi.localIP().toString();
    Serial.printf("WiFi connected: ssid=%s ip=%s\n", gConfig.wifi_ssid.c_str(), ip.c_str());
    if (!gNtpConfigured) {
        configTime(0, 0, "pool.ntp.org", "time.google.com");
        for (int attempt = 0; attempt < 60 && !clockSynced(); ++attempt) delay(100);
        gNtpConfigured = clockSynced();
        if (gNtpConfigured) {
            Serial.printf("clock synced: epoch=%lld\n", static_cast<long long>(time(nullptr)));
        } else {
            Serial.println("NTP is not ready yet; using uptime clock");
        }
    }
    return true;
}

void printHttpError(const char* context, const calure::HttpResponse& response) {
    if (!response.error.empty()) {
        Serial.printf("[%s] network error: %s\n", context, response.error.c_str());
    } else {
        Serial.printf("[%s] HTTP %ld: %.200s\n", context, response.status,
                      response.body.c_str());
    }
}

bool enqueueEvent(const std::string& eventType, const std::string& taskId,
                  long long occurredAt, long long startedAt = 0, long long endedAt = 0,
                  int durationSeconds = 0) {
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
    if (!error.empty() || !body.is_object()) {
        Serial.printf("tasks parse error: %s\n", error.c_str());
        return;
    }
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
    printSettings();
}

void pushOfflineEvents() {
    if (!gConfig.paired || !gTransport) return;
    auto pending = gJournal.pending();
    if (pending.empty()) {
        Serial.println("no pending events");
        return;
    }
    for (const auto& event : pending) gJournal.mark_attempt(event.client_event_id);
    calure::Json request = calure::events_request_json(pending);
    calure::HttpResponse response = gTransport->request(
        "POST", "/api/v1/iot/events", gConfig.device_token, request.dump());
    if (!response.transport_ok() || response.status != 200) {
        calure_fw::saveJournal(gJournal);
        printHttpError("events", response);
        Serial.printf("events remain pending=%u\n",
                      static_cast<unsigned int>(gJournal.pending_count()));
        return;
    }
    std::string error;
    calure::Json body = calure::Json::parse(response.body, &error);
    if (error.empty() && body.is_object()) {
        std::string summary;
        gJournal.apply_sync_results(body, &summary);
        Serial.printf("events sync: %s\n", summary.c_str());
    } else {
        Serial.printf("events parse error: %s\n", error.c_str());
    }
    calure_fw::saveJournal(gJournal);
    Serial.printf("events pending=%u\n", static_cast<unsigned int>(gJournal.pending_count()));
}

void sendHeartbeat() {
    if (!gConfig.paired || !gTransport) return;
    calure::Json payload = calure::Json::object();
    payload.set("firmware_version", calure::Json(kFirmwareVersion));
    calure::Json info = calure::Json::object();
#ifdef CALURE_WOKWI
    info.set("platform", calure::Json("wokwi-esp32"));
#else
    info.set("platform", calure::Json("esp32-devkit"));
#endif
    payload.set("payload", info);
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
        std::string serverTime = body.get_string("server_time", "");
        Serial.printf("heartbeat ok%s%s\n", serverTime.empty() ? "" : ", server_time=",
                      serverTime.c_str());
    }
}

bool ensureNetwork() {
    if (gNetworkOffline) {
        Serial.println("network is offline (use NET ON)");
        return false;
    }
    if (!connectWifi()) return false;
    if (gTransport) gTransport->setBaseUrl(gConfig.server_url);
    return true;
}

void fullSync() {
    if (!gConfig.paired || !gTransport) {
        Serial.println("device is not paired (use PAIR <code>)");
        return;
    }
    if (!ensureNetwork()) return;
    sendHeartbeat();
    pushOfflineEvents();
    syncTasksAndSettings();
    sendBleStatus();
    gLastSyncMs = millis();
}

void pairDevice(const std::string& code, const std::string& name) {
    if (!ensureNetwork()) {
        gDisplay.showMessage("Pair failed", "No network");
        return;
    }
    calure::Json payload = calure::Json::object();
    payload.set("pairing_code", calure::Json(upperCopy(trimCopy(code))));
    payload.set("name", calure::Json(name.empty() ? gConfig.device_name : name));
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
    if (!error.empty() || !body.is_object()) {
        Serial.printf("pair parse error: %s\n", error.c_str());
        return;
    }
    gConfig.device_token = body.get_string("device_token");
    gConfig.device_id = body.get_string("device_id");
    gConfig.team_id = body.get_string("team_id");
    gConfig.device_name = body.get_string("name", name.empty() ? gConfig.device_name : name);
    gConfig.paired = !gConfig.device_token.empty();
    const calure::Json* settingsValue = body.get("settings");
    if (settingsValue && settingsValue->is_object()) {
        calure::settings_from_json(*settingsValue, gConfig.settings);
    }
    gStore.save(gConfig);
    Serial.printf("device paired: name=%s device_id=%s team_id=%s\n",
                  gConfig.device_name.c_str(), gConfig.device_id.c_str(),
                  gConfig.team_id.c_str());
    Serial.println("device token stored locally; server keeps only its SHA-256 hash");
    fullSync();
    gDisplay.showMessage("Paired", "Ready");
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
    printSettings();
    sendBleStatus();
}

std::vector<calure::TaskItem> activeTasksSorted(long long now) {
    auto sorted = calure::sort_tasks_by_urgency(gTasks, now);
    std::vector<calure::TaskItem> active;
    for (const auto& task : sorted) {
        if (!calure::is_task_done(task)) active.push_back(task);
    }
    return active;
}

bool selectTask(const calure::TaskItem& task) {
    std::string error;
    if (!gTimer.select_task(task.id, error)) {
        Serial.printf("timer error: %s\n", error.c_str());
        gDisplay.showMessage("Stop timer first", "");
        return false;
    }
    enqueueEvent("task_selected", task.id, currentEpoch());
    Serial.printf("selected task: %s\n", task.title.c_str());
    gDisplay.showMessage("Task selected", task.title);
    return true;
}

void selectByDelta(int delta) {
    auto active = activeTasksSorted(currentEpoch());
    if (active.empty()) {
        Serial.println("no active tasks; run SYNC first");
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
    selectTask(active[nextIndex]);
}

void selectTaskCommand(const std::string& argument) {
    std::string value = trimCopy(argument);
    if (value.empty()) {
        Serial.println("usage: SELECT <number|id-prefix>");
        return;
    }
    auto active = activeTasksSorted(currentEpoch());
    if (active.empty()) {
        Serial.println("no active tasks; run SYNC first");
        return;
    }
    bool numeric = true;
    for (char c : value) {
        if (!isdigit(static_cast<unsigned char>(c))) {
            numeric = false;
            break;
        }
    }
    int index = -1;
    if (numeric) {
        int number = atoi(value.c_str());
        if (number >= 1 && number <= static_cast<int>(active.size())) index = number - 1;
    } else {
        for (size_t i = 0; i < active.size(); ++i) {
            if (active[i].id.rfind(value, 0) == 0) {
                index = static_cast<int>(i);
                break;
            }
        }
    }
    if (index < 0) {
        Serial.println("task not found in cached active list");
        return;
    }
    selectTask(active[index]);
}

void startTimerCommand() {
    const long long now = currentEpoch();
    std::string error;
    if (!gTimer.start(now, error)) {
        Serial.printf("timer error: %s\n", error.c_str());
        gDisplay.showMessage("Timer error", error);
        return;
    }
    enqueueEvent("timer_started", gTimer.selected_task(), now);
    Serial.println("timer started");
    sendBleStatus();
}

void pauseTimerCommand() {
    const long long now = currentEpoch();
    std::string error;
    if (!gTimer.pause(now, error)) {
        Serial.printf("timer error: %s\n", error.c_str());
        gDisplay.showMessage("Timer error", error);
        return;
    }
    enqueueEvent("timer_paused", gTimer.selected_task(), now);
    Serial.println("timer paused");
    sendBleStatus();
}

void resumeTimerCommand() {
    const long long now = currentEpoch();
    std::string error;
    if (!gTimer.resume(now, error)) {
        Serial.printf("timer error: %s\n", error.c_str());
        gDisplay.showMessage("Timer error", error);
        return;
    }
    enqueueEvent("timer_resumed", gTimer.selected_task(), now);
    Serial.println("timer resumed");
    sendBleStatus();
}

void stopTimerCommand() {
    const long long now = currentEpoch();
    std::string taskId = gTimer.selected_task();
    calure::TimerStopResult result = gTimer.stop(now);
    if (!result.ok) {
        Serial.printf("timer error: %s\n", result.error.c_str());
        gDisplay.showMessage("Timer error", result.error);
        return;
    }
    enqueueEvent("timer_stopped", taskId, result.ended_at, result.started_at,
                 result.ended_at, result.duration_seconds);
    Serial.printf("timer stopped: duration=%s (%d s), window %s..%s\n",
                  calure::format_duration(result.duration_seconds).c_str(),
                  result.duration_seconds,
                  calure::format_local_datetime(result.started_at,
                                                gConfig.settings.utc_offset_minutes)
                      .c_str(),
                  calure::format_local_datetime(result.ended_at,
                                                gConfig.settings.utc_offset_minutes)
                      .c_str());
    if (gConfig.settings.buzzer) {
        tone(kBuzzerPin, 1800, 120);
    }
    sendBleStatus();
}

void toggleTimer() {
    const long long now = currentEpoch();
    std::string error;
    if (gTimer.state() == calure::TimerState::Idle) {
        if (gTimer.selected_task().empty()) {
            auto active = activeTasksSorted(now);
            if (active.empty()) {
                gDisplay.showMessage("No tasks", "Sync first");
                return;
            }
            gTimer.select_task(active.front().id, error);
        }
        startTimerCommand();
    } else if (gTimer.state() == calure::TimerState::Running) {
        pauseTimerCommand();
    } else {
        resumeTimerCommand();
    }
}

void setOfflineMode(bool offline) {
    gNetworkOffline = offline;
    if (gTransport) gTransport->setOffline(offline);
    if (offline) {
        Serial.println("network is OFF (offline demo mode); timer events stay in journal");
        gDisplay.showMessage("Offline mode", "Events saved");
    } else {
        if (WiFi.status() != WL_CONNECTED) connectWifi();
        Serial.printf("network is ON (wifi=%s)\n",
                      WiFi.status() == WL_CONNECTED ? "connected" : "disconnected");
        gDisplay.showMessage("Network", networkOnline() ? "Online" : "No WiFi");
    }
}

void handleCommand(const std::string& raw) {
    std::string line = trimCopy(raw);
    if (line.empty()) return;
    size_t space = line.find(' ');
    std::string keyword = upperCopy(space == std::string::npos ? line : line.substr(0, space));
    std::string rest = space == std::string::npos ? "" : trimCopy(line.substr(space + 1));

    if (keyword == "HELP" || keyword == "?") {
        printHelp();
    } else if (keyword == "STATUS") {
        printStatus();
    } else if (keyword == "TASKS") {
        printTasks();
    } else if (keyword == "EVENTS") {
        printEvents();
    } else if (keyword == "PAIR") {
        size_t split = rest.find(' ');
        std::string code = split == std::string::npos ? rest : trimCopy(rest.substr(0, split));
        std::string name = split == std::string::npos ? "" : trimCopy(rest.substr(split + 1));
        if (code.empty()) {
            Serial.println("usage: PAIR <code> [name]");
        } else {
            pairDevice(code, name);
        }
    } else if (keyword == "WIFI") {
        size_t bar = rest.find('|');
        if (bar == std::string::npos) {
            Serial.println("usage: WIFI <ssid>|<password>");
        } else {
            gConfig.wifi_ssid = trimCopy(rest.substr(0, bar));
            gConfig.wifi_password = rest.substr(bar + 1);
            gStore.saveWifi(gConfig.wifi_ssid, gConfig.wifi_password);
            connectWifi();
            sendBleStatus();
        }
    } else if (keyword == "SERVER") {
        if (rest.empty()) {
            Serial.println("usage: SERVER <url>");
        } else {
            gConfig.server_url = rest;
            gStore.saveServerUrl(gConfig.server_url);
            if (gTransport) gTransport->setBaseUrl(gConfig.server_url);
            Serial.printf("server: %s\n", gConfig.server_url.c_str());
        }
    } else if (keyword == "SYNC") {
        std::string action = upperCopy(rest);
        if (action == "PULL") {
            if (!gConfig.paired) {
                Serial.println("device is not paired (use PAIR <code>)");
            } else if (ensureNetwork()) {
                syncTasksAndSettings();
            }
        } else if (action == "PUSH") {
            if (!gConfig.paired) {
                Serial.println("device is not paired (use PAIR <code>)");
            } else if (!ensureNetwork()) {
                Serial.printf("events remain pending=%u\n",
                              static_cast<unsigned int>(gJournal.pending_count()));
            } else {
                pushOfflineEvents();
            }
        } else if (action.empty() || action == "FULL") {
            fullSync();
        } else {
            Serial.println("usage: SYNC [PULL|PUSH]");
        }
    } else if (keyword == "NET") {
        std::string action = upperCopy(rest);
        if (action == "OFF") setOfflineMode(true);
        else if (action == "ON") setOfflineMode(false);
        else if (action.empty() || action == "STATUS") {
            Serial.printf("network: wifi=%s offline-demo=%s\n",
                          WiFi.status() == WL_CONNECTED ? "connected" : "disconnected",
                          gNetworkOffline ? "ON" : "off");
        } else {
            Serial.println("usage: NET ON|OFF|STATUS");
        }
    } else if (keyword == "SELECT") {
        selectTaskCommand(rest);
    } else if (keyword == "NEXT") {
        selectByDelta(1);
    } else if (keyword == "PREV") {
        selectByDelta(-1);
    } else if (keyword == "START") {
        startTimerCommand();
    } else if (keyword == "PAUSE") {
        pauseTimerCommand();
    } else if (keyword == "RESUME") {
        resumeTimerCommand();
    } else if (keyword == "STOP") {
        stopTimerCommand();
    } else if (keyword == "TIMER") {
        std::string action = upperCopy(rest);
        if (action == "START") startTimerCommand();
        else if (action == "PAUSE") pauseTimerCommand();
        else if (action == "RESUME") resumeTimerCommand();
        else if (action == "STOP") stopTimerCommand();
        else if (action.empty() || action == "STATUS") printTimerStatus();
        else Serial.println("usage: TIMER START|PAUSE|RESUME|STOP|STATUS");
    } else if (keyword == "SET") {
        applySettingPairs(rest);
    } else if (keyword == "SETTINGS") {
        std::string action = upperCopy(rest);
        if (action.empty() || action == "SHOW") {
            printSettings();
        } else if (action == "RESET") {
            gConfig.settings = calure::DeviceSettings();
            gStore.saveSettings(gConfig.settings);
            Serial.println("settings reset to defaults");
            printSettings();
            sendBleStatus();
        } else {
            Serial.println("usage: SETTINGS [SHOW|RESET]");
        }
    } else if (keyword == "PRUNE") {
        gJournal.prune_synced();
        calure_fw::saveJournal(gJournal);
        Serial.printf("pruned synced events; remaining=%u\n",
                      static_cast<unsigned int>(gJournal.size()));
    } else {
        Serial.printf("unknown command '%s' (type HELP)\n", keyword.c_str());
    }
    gLastDisplayMs = 0;
}

void queueCommand(const std::string& command) {
    if (gCommandQueue == nullptr || command.empty()) return;
    CommandMessage message{};
    strncpy(message.text, command.c_str(), sizeof(message.text) - 1);
    xQueueSend(gCommandQueue, &message, 0);
}

void handleButton() {
    const unsigned long now = millis();
    bool down = digitalRead(kButtonPin) == LOW;
    if (gShortClickPending && !down && now - gShortClickPendingAt >= kDoubleClickMs) {
        gShortClickPending = false;
        toggleTimer();
        gLastDisplayMs = 0;
    }
    if (down && !gButtonWasDown) {
        gButtonDownAt = now;
        gButtonWasDown = true;
        if (gShortClickPending &&
            now - gShortClickPendingAt <= kDoubleClickMs) {
            gSecondClick = true;
        } else {
            if (gShortClickPending) {
                gShortClickPending = false;
                toggleTimer();
            }
            gSecondClick = false;
        }
    } else if (!down && gButtonWasDown) {
        gButtonWasDown = false;
        unsigned long held = now - gButtonDownAt;
        if (held >= kLongPressMs) {
            gShortClickPending = false;
            gSecondClick = false;
            gDisplay.showMessage("Syncing...", "");
            fullSync();
            gDisplay.showMessage("Sync done", networkOnline() ? "Online" : "Offline");
        } else if (held >= kDebounceMs) {
            if (gSecondClick) {
                gSecondClick = false;
                gShortClickPending = false;
                stopTimerCommand();
            } else {
                gShortClickPending = true;
                gShortClickPendingAt = now;
            }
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
    gDisplay.render(gConfig.settings, gTimer, taskTitle(gTimer.selected_task()), deadline,
                    now, networkOnline(), bleConnected(), gConfig.paired,
                    gJournal.pending_count());
}

}  // namespace

void setup() {
    gConsole.begin(115200);
    delay(200);
#ifdef CALURE_WOKWI
    Serial.println("Calure ESP32 timer starting (Wokwi simulator)");
#else
    Serial.println("Calure ESP32 timer starting");
#endif

    if (!LittleFS.begin(true)) {
        // Arduino-ESP32 2.0.x only auto-formats on ESP_FAIL; a fresh Wokwi
        // partition can return a LittleFS corruption error, so format explicitly.
        Serial.println("LittleFS mount failed; formatting partition...");
        if (LittleFS.format() && LittleFS.begin(false)) {
            Serial.println("LittleFS formatted and mounted");
        } else {
            Serial.println("LittleFS format failed; journal will not persist");
        }
    }
    gStore.begin();
    gConfig = calure_fw::PersistedConfig{};
    gConfig.settings = calure::DeviceSettings();
    gConfig.wifi_ssid = kDefaultWifiSsid;
    gConfig.wifi_password = kDefaultWifiPassword;
    gConfig.server_url = kDefaultServerUrl;
    uint64_t mac = ESP.getEfuseMac();
    char serial[32];
    snprintf(serial, sizeof(serial), "esp32-%04x%04x",
             static_cast<unsigned int>((mac >> 32) & 0xFFFF),
             static_cast<unsigned int>(mac & 0xFFFF));
    gConfig.serial_number = serial;
    gConfig.device_name = std::string("CalureTimer-") + serial;
    gStore.load(gConfig);
    if (gConfig.wifi_ssid.empty()) gConfig.wifi_ssid = kDefaultWifiSsid;

    gEventPrefix = gConfig.serial_number.empty() ? "esp32" : gConfig.serial_number;
    gTransport.reset(new calure_fw::Esp32HttpTransport(gConfig.server_url, kAllowInsecureTls));
    gDisplay.begin();
    calure_fw::loadJournal(gJournal);
    calure_fw::loadTasks(gTasks);

    pinMode(kButtonPin, INPUT_PULLUP);
    pinMode(kEncoderPinA, INPUT_PULLUP);
    pinMode(kEncoderPinB, INPUT_PULLUP);
    pinMode(kBuzzerPin, OUTPUT);
    gLastEncoderA = digitalRead(kEncoderPinA);

    gCommandQueue = xQueueCreate(8, sizeof(CommandMessage));
    gConsole.setLineHandler(queueCommand);
#ifndef CALURE_WOKWI
    gBle.setCommandHandler(queueCommand);
    gBle.begin(gConfig.device_name);
#endif

    if (!gConfig.wifi_ssid.empty()) {
        gDisplay.showMessage("Calure Timer", "Connecting WiFi");
        bool connected = connectWifi();
        gDisplay.showMessage("Calure Timer", connected ? "WiFi OK" : "WiFi failed");
    }
    printHelp();
    printStatus();
    if (gConfig.paired) {
        fullSync();
    } else {
        gDisplay.showMessage("Calure Timer", "PAIR via Serial");
    }
    gLastSyncMs = millis();
    gLastDisplayMs = 0;
}

void loop() {
    gConsole.poll();
    CommandMessage message{};
    while (gCommandQueue != nullptr && xQueueReceive(gCommandQueue, &message, 0) == pdTRUE) {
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
    if (gConfig.paired && !gNetworkOffline && nowMs - gLastSyncMs >= syncIntervalMs) {
        gLastSyncMs = nowMs;
        fullSync();
    }
    delay(10);
}
