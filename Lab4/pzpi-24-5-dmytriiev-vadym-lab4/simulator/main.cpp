/// Host simulator of the Calure ESP32 timer firmware.
///
/// Uses the same portable core (timer, task scoring, settings, offline journal,
/// JSON protocol) as the firmware and talks to the deployed server over HTTPS.

#include "calure_core.hpp"
#include "host_transport.hpp"
#include "json.hpp"

#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
#include <unistd.h>

using namespace calure;

namespace {

const char* kFirmwareVersion = "host-sim-1.0";

std::string env_or(const char* name, const std::string& fallback) {
    const char* value = std::getenv(name);
    return (value && *value) ? std::string(value) : fallback;
}

std::string home_dir() {
    std::string configured = env_or("CALURE_IOT_HOME", "");
    if (!configured.empty()) return configured;
    std::string home = env_or("HOME", ".");
    return home + "/.config/calure_iot_sim";
}


bool read_file(const std::string& path, std::string& content) {
    std::ifstream stream(path);
    if (!stream) return false;
    std::ostringstream buffer;
    buffer << stream.rdbuf();
    content = buffer.str();
    return true;
}

bool write_file(const std::string& path, const std::string& content) {
    std::ofstream stream(path, std::ios::trunc);
    if (!stream) return false;
    stream << content;
    return static_cast<bool>(stream);
}

std::vector<std::string> split_quoted(const std::string& line) {
    std::vector<std::string> tokens;
    std::string current;
    bool in_token = false;
    char quote = 0;
    for (char c : line) {
        if (quote) {
            if (c == quote) {
                quote = 0;
            } else {
                current.push_back(c);
            }
        } else if (c == '"' || c == '\'') {
            quote = c;
            in_token = true;
        } else if (std::isspace(static_cast<unsigned char>(c))) {
            if (in_token) {
                tokens.push_back(current);
                current.clear();
                in_token = false;
            }
        } else {
            current.push_back(c);
            in_token = true;
        }
    }
    if (in_token) tokens.push_back(current);
    return tokens;
}

std::string mask_token(const std::string& token) {
    if (token.size() <= 18) return token.empty() ? "(none)" : token;
    return token.substr(0, 16) + "…";
}

long long now_seconds() {
    return static_cast<long long>(std::time(nullptr));
}

struct DeviceState {
    bool paired = false;
    std::string device_token;
    std::string device_id;
    std::string team_id;
    std::string device_name = "ESP32 Timer";
    std::string serial_number = "esp32-sim-001";
    bool network_enabled = true;
    TimerState timer_state = TimerState::Idle;
    std::string timer_task_id;
    long long timer_session_started = 0;
    long long timer_segment_started = 0;
    long long timer_accumulated = 0;
};

class SimulatorApp {
public:
    SimulatorApp()
        : directory_(home_dir()),
          transport_(transport_options()),
          settings_(DeviceSettings()) {
        std::filesystem::create_directories(directory_);
        event_prefix_ = "sim-" + std::to_string(getpid());
        load_all();
    }

    int run_interactive() {
        std::cout << "Calure IoT simulator (same core as ESP32 firmware)\n"
                  << "Type 'help' for commands, 'quit' to exit.\n";
        std::string line;
        while (true) {
            std::cout << "\ncalure-iot> " << std::flush;
            if (!std::getline(std::cin, line)) break;
            auto tokens = split_quoted(line);
            if (tokens.empty()) continue;
            if (tokens[0] == "quit" || tokens[0] == "exit") break;
            execute(tokens);
        }
        return 0;
    }

    int run_command(const std::vector<std::string>& tokens) {
        execute(tokens);
        return 0;
    }

private:
    std::string directory_;
    HttpTransport transport_;
    DeviceState state_;
    DeviceSettings settings_;
    Timer timer_;
    Journal journal_;
    std::vector<TaskItem> tasks_;
    std::string event_prefix_;

    static TransportOptions transport_options() {
        TransportOptions options;
        options.base_url = env_or("CALURE_SERVER_URL", "http://127.0.0.1:8000");
        std::string insecure = env_or("CALURE_TLS_INSECURE", "0");
        options.insecure_tls = (insecure == "1" || insecure == "true" || insecure == "yes");
        return options;
    }

    std::string path(const std::string& name) const {
        return directory_ + "/" + name;
    }

    void load_all() {
        std::string content;
        if (read_file(path("settings.json"), content)) {
            std::string error;
            Json parsed = Json::parse(content, &error);
            if (error.empty()) settings_from_json(parsed, settings_);
        }
        if (read_file(path("state.json"), content)) {
            std::string error;
            Json parsed = Json::parse(content, &error);
            if (error.empty() && parsed.is_object()) {
                state_.paired = parsed.get_bool("paired", false);
                state_.device_token = parsed.get_string("device_token");
                state_.device_id = parsed.get_string("device_id");
                state_.team_id = parsed.get_string("team_id");
                state_.device_name = parsed.get_string("device_name", state_.device_name);
                state_.serial_number = parsed.get_string("serial_number", state_.serial_number);
                state_.network_enabled = parsed.get_bool("network_enabled", true);
                std::string timer_state = parsed.get_string("timer_state", "idle");
                state_.timer_state = timer_state == "running"
                                         ? TimerState::Running
                                         : (timer_state == "paused" ? TimerState::Paused
                                                                    : TimerState::Idle);
                state_.timer_task_id = parsed.get_string("timer_task_id");
                state_.timer_session_started = parsed.get_int("timer_session_started", 0);
                state_.timer_segment_started = parsed.get_int("timer_segment_started", 0);
                state_.timer_accumulated = parsed.get_int("timer_accumulated", 0);
                timer_.restore(state_.timer_state, state_.timer_task_id,
                               state_.timer_session_started, state_.timer_segment_started,
                               state_.timer_accumulated);
            }
        }
        transport_.set_network_enabled(state_.network_enabled);
        if (read_file(path("journal.json"), content)) {
            std::string error;
            Json parsed = Json::parse(content, &error);
            if (error.empty()) journal_.from_json(parsed, &error);
        }
        if (read_file(path("tasks.json"), content)) {
            std::string error;
            Json parsed = Json::parse(content, &error);
            if (error.empty() && parsed.is_object()) {
                const Json* array = parsed.get("tasks");
                if (array && array->is_array()) {
                    tasks_.clear();
                    for (const Json& item : array->items()) {
                        TaskItem task;
                        if (task_from_json(item, task)) tasks_.push_back(task);
                    }
                }
            }
        }
    }

    void save_state() {
        state_.timer_state = timer_.state();
        state_.timer_task_id = timer_.selected_task();
        state_.timer_session_started = timer_.session_started_at();
        state_.timer_segment_started = timer_.segment_started_at();
        state_.timer_accumulated = timer_.accumulated_seconds();
        Json value = Json::object();
        value.set("paired", Json(state_.paired));
        value.set("device_token", Json(state_.device_token));
        value.set("device_id", Json(state_.device_id));
        value.set("team_id", Json(state_.team_id));
        value.set("device_name", Json(state_.device_name));
        value.set("serial_number", Json(state_.serial_number));
        value.set("network_enabled", Json(state_.network_enabled));
        value.set("timer_state", Json(timer_state_name(state_.timer_state)));
        value.set("timer_task_id", Json(state_.timer_task_id));
        value.set("timer_session_started", Json(state_.timer_session_started));
        value.set("timer_segment_started", Json(state_.timer_segment_started));
        value.set("timer_accumulated", Json(state_.timer_accumulated));
        write_file(path("state.json"), value.dump() + "\n");
    }

    void save_settings() {
        write_file(path("settings.json"), settings_to_json(settings_).dump() + "\n");
    }

    void save_journal() {
        write_file(path("journal.json"), journal_.to_json().dump() + "\n");
    }

    void save_tasks() {
        Json root = Json::object();
        Json array = Json::array();
        for (const TaskItem& task : tasks_) array.push(task_to_json(task));
        root.set("tasks", array);
        write_file(path("tasks.json"), root.dump() + "\n");
    }

    const TaskItem* task_by_id(const std::string& id) const {
        for (const TaskItem& task : tasks_) {
            if (task.id == id) return &task;
        }
        return nullptr;
    }

    std::string task_title(const std::string& id) const {
        const TaskItem* task = task_by_id(id);
        return task ? task->title : "task " + id.substr(0, 8);
    }

    void print_settings() const {
        std::cout << "Settings:\n"
                  << "  locale=" << settings_.locale
                  << " timezone=" << settings_.timezone
                  << " utc_offset_minutes=" << settings_.utc_offset_minutes << "\n"
                  << "  brightness=" << settings_.brightness
                  << " work_minutes=" << settings_.work_minutes
                  << " break_minutes=" << settings_.break_minutes << "\n"
                  << "  sync_interval_seconds=" << settings_.sync_interval_seconds
                  << " display_timeout_seconds=" << settings_.display_timeout_seconds
                  << " buzzer=" << (settings_.buzzer ? "true" : "false") << "\n";
    }

    void print_status() const {
        std::cout << "Calure IoT simulator status\n"
                  << "  server: " << transport_.base_url() << "\n"
                  << "  network: " << (state_.network_enabled ? "online" : "OFFLINE") << "\n"
                  << "  paired: " << (state_.paired ? "yes" : "no");
        if (state_.paired) {
            std::cout << " | device=" << state_.device_name
                      << " | serial=" << state_.serial_number
                      << " | team=" << state_.team_id.substr(0, 8)
                      << " | token=" << mask_token(state_.device_token);
        }
        std::cout << "\n";
        print_settings();
        const long long now = now_seconds();
        std::cout << "  timer: " << timer_state_name(timer_.state())
                  << " | task="
                  << (timer_.selected_task().empty() ? "(none)"
                                                     : task_title(timer_.selected_task()))
                  << " | elapsed=" << format_duration(timer_.elapsed(now)) << "\n"
                  << "  tasks cached: " << tasks_.size()
                  << " | journal: pending=" << journal_.pending_count()
                  << " total=" << journal_.size() << "\n";
    }

    void print_help() const {
        std::cout
            << "Commands:\n"
            << "  status                         show device, settings, timer and journal\n"
            << "  pair <code> <name> [serial]    pair device with a team pairing code\n"
            << "  settings show                  print device settings\n"
            << "  settings set <key> <value>     change setting (validated locally)\n"
            << "  settings reset                 restore defaults\n"
            << "  net on|off|status              simulate offline mode\n"
            << "  sync pull                      fetch tasks and settings from server\n"
            << "  sync push                      upload pending offline journal events\n"
            << "  sync                           push then pull\n"
            << "  heartbeat                      send heartbeat and refresh settings\n"
            << "  tasks                          list cached tasks by urgency score\n"
            << "  select <number|id-prefix>      select task for the timer\n"
            << "  timer start|pause|resume|stop  control the timer (queues events offline)\n"
            << "  timer status                   show current timer state\n"
            << "  events                         list journal events and sync status\n"
            << "  prune                          remove already synced events\n"
            << "  clear-journal                  clear the offline journal\n"
            << "  quit / exit                    leave interactive mode\n";
    }

    bool require_paired() const {
        if (!state_.paired || state_.device_token.empty()) {
            std::cout << "Error: device is not paired. Use 'pair <code> <name>' first.\n";
            return false;
        }
        return true;
    }

    static void print_http_error(const HttpResponse& response) {
        if (!response.error.empty()) {
            std::cout << "Network error: " << response.error << "\n";
            return;
        }
        std::string detail = "HTTP " + std::to_string(response.status);
        std::string parse_error;
        Json body = Json::parse(response.body, &parse_error);
        if (parse_error.empty() && body.is_object()) {
            const Json* field = body.get("detail");
            if (field && field->is_string()) detail += ": " + field->as_string();
        } else if (!response.body.empty()) {
            detail += ": " + response.body.substr(0, 160);
        }
        std::cout << "Server error: " << detail << "\n";
    }

    bool enqueue_event(const std::string& event_type, const std::string& task_id,
                       long long occurred_at, long long started_at = 0,
                       long long ended_at = 0, int duration_seconds = 0) {
        JournalEvent event;
        event.client_event_id = make_client_event_id(event_prefix_, occurred_at);
        event.event_type = event_type;
        event.task_id = task_id;
        event.occurred_at = occurred_at;
        event.started_at = started_at;
        event.ended_at = ended_at;
        event.duration_seconds = duration_seconds;
        std::string error;
        if (!journal_.enqueue(event, &error)) {
            std::cout << "Could not enqueue event: " << error << "\n";
            return false;
        }
        save_journal();
        return true;
    }

    void command_pair(const std::vector<std::string>& tokens) {
        if (tokens.size() < 3) {
            std::cout << "Usage: pair <code> <name> [serial]\n";
            return;
        }
        std::string code = tokens[1];
        std::transform(code.begin(), code.end(), code.begin(),
                       [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
        std::string name = tokens[2];
        std::string serial = tokens.size() > 3 ? tokens[3] : state_.serial_number;
        Json payload = Json::object();
        payload.set("pairing_code", Json(code));
        payload.set("name", Json(name));
        payload.set("serial_number", Json(serial));
        payload.set("firmware_version", Json(kFirmwareVersion));
        HttpResponse response = transport_.request("POST", "/api/v1/iot/pair", "",
                                                  payload.dump());
        if (!response.ok()) {
            print_http_error(response);
            return;
        }
        std::string error;
        Json body = Json::parse(response.body, &error);
        if (!error.empty() || !body.is_object()) {
            std::cout << "Error: invalid JSON response from server\n";
            return;
        }
        state_.paired = true;
        state_.device_token = body.get_string("device_token");
        state_.device_id = body.get_string("device_id");
        state_.team_id = body.get_string("team_id");
        state_.device_name = body.get_string("name", name);
        state_.serial_number = serial;
        const Json* settings_value = body.get("settings");
        if (settings_value) {
            settings_from_json(*settings_value, settings_);
            save_settings();
        }
        save_state();
        std::cout << "Paired successfully.\n"
                  << "  device_id=" << state_.device_id << "\n"
                  << "  team_id=" << state_.team_id << "\n"
                  << "  token=" << mask_token(state_.device_token)
                  << " (stored locally; only SHA-256 hash is on the server)\n";
        print_settings();
    }

    void command_settings(const std::vector<std::string>& tokens) {
        if (tokens.size() < 2 || tokens[1] == "show") {
            print_settings();
            return;
        }
        if (tokens[1] == "reset") {
            settings_ = DeviceSettings();
            save_settings();
            std::cout << "Settings reset to defaults.\n";
            print_settings();
            return;
        }
        if (tokens[1] != "set" || tokens.size() < 4) {
            std::cout << "Usage: settings show | settings set <key> <value> | settings reset\n";
            return;
        }
        const std::string key = tokens[2];
        const std::string value = tokens[3];
        DeviceSettings candidate = settings_;
        auto parse_int = [&value](int& target) -> bool {
            try {
                size_t consumed = 0;
                int parsed = std::stoi(value, &consumed);
                if (consumed != value.size()) return false;
                target = parsed;
                return true;
            } catch (...) {
                return false;
            }
        };
        auto parse_bool = [&value](bool& target) -> bool {
            if (value == "true" || value == "1" || value == "yes" || value == "on") {
                target = true;
                return true;
            }
            if (value == "false" || value == "0" || value == "no" || value == "off") {
                target = false;
                return true;
            }
            return false;
        };
        bool changed = true;
        if (key == "locale") candidate.locale = value;
        else if (key == "timezone") candidate.timezone = value;
        else if (key == "utc_offset_minutes") changed = parse_int(candidate.utc_offset_minutes);
        else if (key == "brightness") changed = parse_int(candidate.brightness);
        else if (key == "work_minutes") changed = parse_int(candidate.work_minutes);
        else if (key == "break_minutes") changed = parse_int(candidate.break_minutes);
        else if (key == "sync_interval_seconds") changed = parse_int(candidate.sync_interval_seconds);
        else if (key == "display_timeout_seconds") changed = parse_int(candidate.display_timeout_seconds);
        else if (key == "buzzer") changed = parse_bool(candidate.buzzer);
        else changed = false;
        if (!changed) {
            std::cout << "Error: unknown key or invalid value for '" << key << "'.\n";
            return;
        }
        std::string error;
        if (!validate_settings(candidate, error)) {
            std::cout << "Error: " << error << "\n";
            return;
        }
        settings_ = candidate;
        save_settings();
        std::cout << "Saved setting " << key << "=" << value << ".\n";
        print_settings();
    }

    void command_sync_pull() {
        if (!require_paired()) return;
        HttpResponse response = transport_.request("GET", "/api/v1/iot/tasks",
                                                  state_.device_token);
        if (!response.ok()) {
            print_http_error(response);
            return;
        }
        std::string error;
        Json body = Json::parse(response.body, &error);
        if (!error.empty() || !body.is_object()) {
            std::cout << "Error: invalid JSON in tasks response: " << error << "\n";
            return;
        }
        const Json* settings_value = body.get("settings");
        if (settings_value) {
            settings_from_json(*settings_value, settings_);
            save_settings();
        }
        tasks_.clear();
        const Json* array = body.get("tasks");
        if (array && array->is_array()) {
            for (const Json& item : array->items()) {
                TaskItem task;
                if (task_from_json(item, task)) tasks_.push_back(task);
            }
        }
        save_tasks();
        const long long now = now_seconds();
        std::cout << "Synced " << tasks_.size() << " tasks from server.\n";
        const TaskItem* nearest = nearest_deadline_task(tasks_, now);
        if (nearest) {
            bool overdue = nearest->due_epoch < now;
            std::cout << "  nearest deadline: " << nearest->title << " at "
                      << format_local_datetime(nearest->due_epoch,
                                               settings_.utc_offset_minutes)
                      << (overdue ? " (OVERDUE)" : "") << "\n";
        } else {
            std::cout << "  nearest deadline: none\n";
        }
        const TaskItem* recommended = recommended_task(tasks_, now);
        if (recommended) {
            std::cout << "  recommended task: " << recommended->title
                      << " (score " << task_score(*recommended, now) << ")\n";
        }
        print_settings();
    }

    void command_sync_push() {
        if (!require_paired()) return;
        auto pending = journal_.pending();
        if (pending.empty()) {
            std::cout << "No pending events in the offline journal.\n";
            return;
        }
        for (const JournalEvent& event : pending) {
            journal_.mark_attempt(event.client_event_id);
        }
        Json request = events_request_json(pending);
        HttpResponse response = transport_.request("POST", "/api/v1/iot/events",
                                                  state_.device_token, request.dump());
        if (!response.transport_ok()) {
            save_journal();
            print_http_error(response);
            std::cout << "Events remain in the offline journal (pending="
                      << journal_.pending_count() << ").\n";
            return;
        }
        if (response.status != 200) {
            save_journal();
            print_http_error(response);
            return;
        }
        std::string error;
        Json body = Json::parse(response.body, &error);
        if (!error.empty() || !body.is_object()) {
            std::cout << "Error: invalid JSON in sync response: " << error << "\n";
            return;
        }
        std::string summary;
        journal_.apply_sync_results(body, &summary);
        save_journal();
        std::cout << "Uploaded " << pending.size() << " events: " << summary << "\n";
        const Json* results = body.get("results");
        if (results && results->is_array()) {
            for (const Json& item : results->items()) {
                std::cout << "  " << item.get_string("client_event_id")
                          << " -> " << item.get_string("status");
                if (item.has("session_id") && item.get("session_id")->is_string()) {
                    std::cout << " (session " << item.get_string("session_id").substr(0, 8)
                              << ")";
                }
                if (item.has("detail") && item.get("detail")->is_string() &&
                    !item.get_string("detail").empty()) {
                    std::cout << " [" << item.get_string("detail") << "]";
                }
                std::cout << "\n";
            }
        }
    }

    void command_heartbeat() {
        if (!require_paired()) return;
        Json payload = Json::object();
        payload.set("firmware_version", Json(kFirmwareVersion));
        Json info = Json::object();
        info.set("source", Json("host-sim"));
        payload.set("payload", info);
        HttpResponse response = transport_.request("POST", "/api/v1/iot/heartbeat",
                                                  state_.device_token, payload.dump());
        if (!response.ok()) {
            print_http_error(response);
            return;
        }
        std::string error;
        Json body = Json::parse(response.body, &error);
        if (error.empty() && body.is_object()) {
            const Json* settings_value = body.get("settings");
            if (settings_value && settings_value->is_object()) {
                settings_from_json(*settings_value, settings_);
                save_settings();
            }
        }
        std::cout << "Heartbeat sent at " << body.get_string("server_time", "?") << ".\n";
        print_settings();
    }

    void command_tasks() {
        if (tasks_.empty()) {
            std::cout << "No cached tasks. Run 'sync pull' first.\n";
            return;
        }
        const long long now = now_seconds();
        auto sorted = sort_tasks_by_urgency(tasks_, now);
        const TaskItem* recommended = recommended_task(tasks_, now);
        std::cout << "Cached tasks (sorted by urgency score):\n";
        for (size_t i = 0; i < sorted.size(); ++i) {
            const TaskItem& task = sorted[i];
            bool is_recommended =
                recommended && recommended->id == task.id;
            std::cout << "  " << (i + 1) << ". ";
            if (is_recommended) std::cout << "* ";
            std::cout << task.title << " [" << task.status << ", " << task.priority
                      << ", score " << task_score(task, now) << "]";
            if (task.has_due) {
                std::cout << " due " << format_local_datetime(task.due_epoch,
                                                              settings_.utc_offset_minutes);
                if (task.due_epoch < now && !is_task_done(task)) std::cout << " (OVERDUE)";
            } else {
                std::cout << " no deadline";
            }
            if (timer_.selected_task() == task.id) std::cout << "  <selected>";
            std::cout << "\n            id=" << task.id.substr(0, 8) << "\n";
        }
    }

    void command_select(const std::vector<std::string>& tokens) {
        if (tokens.size() < 2) {
            std::cout << "Usage: select <number|id-prefix>\n";
            return;
        }
        if (tasks_.empty()) {
            std::cout << "No cached tasks. Run 'sync pull' first.\n";
            return;
        }
        const long long now = now_seconds();
        auto sorted = sort_tasks_by_urgency(tasks_, now);
        TaskItem chosen;
        bool found = false;
        const std::string value = tokens[1];
        bool numeric = !value.empty() &&
                       std::all_of(value.begin(), value.end(), [](unsigned char c) {
                           return std::isdigit(c) != 0;
                       });
        if (numeric) {
            size_t index = 0;
            try {
                index = static_cast<size_t>(std::stoul(value));
            } catch (...) {
                index = 0;
            }
            if (index >= 1 && index <= sorted.size()) {
                chosen = sorted[index - 1];
                found = true;
            }
        } else {
            for (const TaskItem& task : sorted) {
                if (task.id.rfind(value, 0) == 0) {
                    chosen = task;
                    found = true;
                    break;
                }
            }
        }
        if (!found) {
            std::cout << "Error: task not found in the cached list.\n";
            return;
        }
        if (is_task_done(chosen)) {
            std::cout << "Error: task is already done or cancelled.\n";
            return;
        }
        std::string error;
        if (!timer_.select_task(chosen.id, error)) {
            std::cout << "Error: " << error << "\n";
            return;
        }
        save_state();
        enqueue_event("task_selected", chosen.id, now);
        std::cout << "Selected task: " << chosen.title << " [" << chosen.id.substr(0, 8)
                  << "]. Pending events: " << journal_.pending_count() << "\n";
    }

    void command_timer(const std::vector<std::string>& tokens) {
        const std::string action = tokens.size() > 1 ? tokens[1] : "status";
        const long long now = now_seconds();
        if (action == "status") {
            std::cout << "Timer state: " << timer_state_name(timer_.state()) << "\n"
                      << "  selected task: "
                      << (timer_.selected_task().empty()
                              ? "(none)"
                              : task_title(timer_.selected_task()))
                      << "\n"
                      << "  elapsed: " << format_duration(timer_.elapsed(now)) << " ("
                      << timer_.elapsed(now) << " s)\n"
                      << "  pending events: " << journal_.pending_count() << "\n";
            return;
        }
        if (action == "start") {
            std::string error;
            if (!timer_.start(now, error)) {
                std::cout << "Error: " << error << "\n";
                return;
            }
            save_state();
            enqueue_event("timer_started", timer_.selected_task(), now);
            std::cout << "Timer started for '" << task_title(timer_.selected_task())
                      << "' at " << format_local_datetime(now, settings_.utc_offset_minutes)
                      << ". Event queued (pending=" << journal_.pending_count() << ").\n";
            return;
        }
        if (action == "pause") {
            std::string error;
            if (!timer_.pause(now, error)) {
                std::cout << "Error: " << error << "\n";
                return;
            }
            save_state();
            enqueue_event("timer_paused", timer_.selected_task(), now);
            std::cout << "Timer paused at " << format_duration(timer_.elapsed(now))
                      << ". Event queued (pending=" << journal_.pending_count() << ").\n";
            return;
        }
        if (action == "resume") {
            std::string error;
            if (!timer_.resume(now, error)) {
                std::cout << "Error: " << error << "\n";
                return;
            }
            save_state();
            enqueue_event("timer_resumed", timer_.selected_task(), now);
            std::cout << "Timer resumed. Event queued (pending=" << journal_.pending_count()
                      << ").\n";
            return;
        }
        if (action == "stop") {
            std::string task_id = timer_.selected_task();
            TimerStopResult result = timer_.stop(now);
            if (!result.ok) {
                std::cout << "Error: " << result.error << "\n";
                return;
            }
            save_state();
            enqueue_event("timer_stopped", task_id, result.ended_at,
                          result.started_at, result.ended_at, result.duration_seconds);
            std::cout << "Timer stopped. Active duration: "
                      << format_duration(result.duration_seconds) << " ("
                      << result.duration_seconds << " s).\n"
                      << "  active window: "
                      << format_local_datetime(result.started_at,
                                               settings_.utc_offset_minutes)
                      << " – "
                      << format_local_datetime(result.ended_at,
                                               settings_.utc_offset_minutes)
                      << "\n  timer_stopped event queued (pending="
                      << journal_.pending_count() << ").\n";
            return;
        }
        std::cout << "Usage: timer start|pause|resume|stop|status\n";
    }

    void command_events() {
        auto events = journal_.all();
        if (events.empty()) {
            std::cout << "Journal is empty.\n";
            return;
        }
        std::cout << "Offline journal (" << events.size() << " events, "
                  << journal_.pending_count() << " pending):\n";
        for (size_t i = 0; i < events.size(); ++i) {
            const JournalEvent& event = events[i];
            std::string status = event.synced ? "synced"
                                              : (event.rejected ? "rejected" : "pending");
            std::cout << "  " << (i + 1) << ". " << event.event_type
                      << " | " << event.client_event_id
                      << " | task="
                      << (event.task_id.empty() ? "-" : event.task_id.substr(0, 8))
                      << " | at "
                      << format_local_datetime(event.occurred_at,
                                               settings_.utc_offset_minutes)
                      << " | " << status << " | attempts=" << event.attempts;
            if (event.event_type == "timer_stopped") {
                std::cout << " | duration=" << format_duration(event.duration_seconds);
            }
            if (!event.last_error.empty()) std::cout << " | " << event.last_error;
            std::cout << "\n";
        }
    }

    void command_net(const std::vector<std::string>& tokens) {
        const std::string action = tokens.size() > 1 ? tokens[1] : "status";
        if (action == "on") {
            state_.network_enabled = true;
            transport_.set_network_enabled(true);
            save_state();
            std::cout << "Network is ON.\n";
        } else if (action == "off") {
            state_.network_enabled = false;
            transport_.set_network_enabled(false);
            save_state();
            std::cout << "Network is OFF (offline mode). Timer events stay in the journal.\n";
        } else if (action == "status") {
            std::cout << "Network is " << (state_.network_enabled ? "ON" : "OFF") << ".\n";
        } else {
            std::cout << "Usage: net on|off|status\n";
        }
    }

    void execute(const std::vector<std::string>& tokens) {
        if (tokens.empty()) return;
        const std::string& command = tokens[0];
        if (command == "help" || command == "?") print_help();
        else if (command == "status") print_status();
        else if (command == "pair") command_pair(tokens);
        else if (command == "settings") command_settings(tokens);
        else if (command == "net") command_net(tokens);
        else if (command == "sync") {
            if (tokens.size() > 1 && tokens[1] == "pull") {
                command_sync_pull();
            } else if (tokens.size() > 1 && tokens[1] == "push") {
                command_sync_push();
            } else {
                command_sync_push();
                if (state_.network_enabled) command_sync_pull();
            }
        } else if (command == "heartbeat") command_heartbeat();
        else if (command == "tasks") command_tasks();
        else if (command == "select") command_select(tokens);
        else if (command == "timer") command_timer(tokens);
        else if (command == "events") command_events();
        else if (command == "prune") {
            journal_.prune_synced();
            save_journal();
            std::cout << "Removed synced events. Remaining: " << journal_.size() << "\n";
        } else if (command == "clear-journal") {
            journal_.clear();
            save_journal();
            std::cout << "Journal cleared.\n";
        } else {
            std::cout << "Unknown command '" << command << "'. Type 'help'.\n";
        }
    }
};

}  // namespace

int main(int argc, char** argv) {
    SimulatorApp app;
    if (argc > 1) {
        std::vector<std::string> tokens;
        for (int i = 1; i < argc; ++i) tokens.emplace_back(argv[i]);
        return app.run_command(tokens);
    }
    return app.run_interactive();
}
