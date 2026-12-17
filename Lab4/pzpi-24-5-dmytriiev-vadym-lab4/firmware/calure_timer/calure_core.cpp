#include "calure_core.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>

namespace calure {

namespace {

long long days_from_civil(int year, unsigned month, unsigned day) {
    year -= month <= 2;
    const int era = (year >= 0 ? year : year - 399) / 400;
    const unsigned yoe = static_cast<unsigned>(year - era * 400);
    const unsigned doy = (153 * (month + (month > 2 ? -3 : 9)) + 2) / 5 + day - 1;
    const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return static_cast<long long>(era) * 146097 + static_cast<long long>(doe) - 719468;
}

void civil_from_days(long long z, int& year, unsigned& month, unsigned& day) {
    z += 719468;
    const long long era = (z >= 0 ? z : z - 146096) / 146097;
    const unsigned doe = static_cast<unsigned>(z - era * 146097);
    const unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    const long long y = static_cast<long long>(yoe) + era * 400;
    const unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    const unsigned mp = (5 * doy + 2) / 153;
    day = doy - (153 * mp + 2) / 5 + 1;
    month = mp < 10 ? mp + 3 : mp - 9;
    year = static_cast<int>(y + (month <= 2));
}

bool parse_digits(const std::string& text, size_t pos, size_t count, int& value) {
    if (pos + count > text.size()) return false;
    value = 0;
    for (size_t i = 0; i < count; ++i) {
        char c = text[pos + i];
        if (c < '0' || c > '9') return false;
        value = value * 10 + (c - '0');
    }
    return true;
}

}  // namespace

// --- Settings ------------------------------------------------------------

bool validate_settings(const DeviceSettings& s, std::string& error) {
    auto fail = [&error](const std::string& text) {
        error = text;
        return false;
    };
    if (s.locale != "uk" && s.locale != "en") {
        return fail("locale must be 'uk' or 'en'");
    }
    if (s.timezone.empty() || s.timezone.size() > 64) {
        return fail("timezone must contain 1..64 characters");
    }
    if (s.utc_offset_minutes < -720 || s.utc_offset_minutes > 840) {
        return fail("utc_offset_minutes must be between -720 and 840");
    }
    if (s.brightness < 1 || s.brightness > 100) {
        return fail("brightness must be between 1 and 100");
    }
    if (s.work_minutes < 5 || s.work_minutes > 120) {
        return fail("work_minutes must be between 5 and 120");
    }
    if (s.break_minutes < 1 || s.break_minutes > 60) {
        return fail("break_minutes must be between 1 and 60");
    }
    if (s.sync_interval_seconds < 10 || s.sync_interval_seconds > 3600) {
        return fail("sync_interval_seconds must be between 10 and 3600");
    }
    if (s.display_timeout_seconds < 10 || s.display_timeout_seconds > 600) {
        return fail("display_timeout_seconds must be between 10 and 600");
    }
    error.clear();
    return true;
}

Json settings_to_json(const DeviceSettings& s) {
    Json value = Json::object();
    value.set("locale", Json(s.locale));
    value.set("timezone", Json(s.timezone));
    value.set("utc_offset_minutes", Json(s.utc_offset_minutes));
    value.set("brightness", Json(s.brightness));
    value.set("work_minutes", Json(s.work_minutes));
    value.set("break_minutes", Json(s.break_minutes));
    value.set("sync_interval_seconds", Json(s.sync_interval_seconds));
    value.set("display_timeout_seconds", Json(s.display_timeout_seconds));
    value.set("buzzer", Json(s.buzzer));
    return value;
}

void settings_from_json(const Json& value, DeviceSettings& s) {
    if (!value.is_object()) return;
    s.locale = value.get_string("locale", s.locale);
    s.timezone = value.get_string("timezone", s.timezone);
    s.utc_offset_minutes = static_cast<int>(value.get_int("utc_offset_minutes", s.utc_offset_minutes));
    s.brightness = static_cast<int>(value.get_int("brightness", s.brightness));
    s.work_minutes = static_cast<int>(value.get_int("work_minutes", s.work_minutes));
    s.break_minutes = static_cast<int>(value.get_int("break_minutes", s.break_minutes));
    s.sync_interval_seconds = static_cast<int>(
        value.get_int("sync_interval_seconds", s.sync_interval_seconds));
    s.display_timeout_seconds = static_cast<int>(
        value.get_int("display_timeout_seconds", s.display_timeout_seconds));
    s.buzzer = value.get_bool("buzzer", s.buzzer);
}

// --- Dates and time ------------------------------------------------------

long long parse_iso8601_utc(const std::string& text, bool* ok) {
    if (ok) *ok = false;
    if (text.size() < 19) return 0;
    int year = 0, month = 0, day = 0, hour = 0, minute = 0, second = 0;
    if (!parse_digits(text, 0, 4, year) || text[4] != '-' ||
        !parse_digits(text, 5, 2, month) || text[7] != '-' ||
        !parse_digits(text, 8, 2, day) || (text[10] != 'T' && text[10] != ' ') ||
        !parse_digits(text, 11, 2, hour) || text[13] != ':' ||
        !parse_digits(text, 14, 2, minute) || text[16] != ':' ||
        !parse_digits(text, 17, 2, second)) {
        return 0;
    }
    if (month < 1 || month > 12 || day < 1 || day > 31 ||
        hour > 23 || minute > 59 || second > 60) {
        return 0;
    }
    size_t pos = 19;
    if (pos < text.size() && text[pos] == '.') {
        ++pos;
        while (pos < text.size() && text[pos] >= '0' && text[pos] <= '9') ++pos;
    }
    int offset_seconds = 0;
    if (pos < text.size()) {
        char zone = text[pos];
        if (zone == 'Z' || zone == 'z') {
            ++pos;
        } else if (zone == '+' || zone == '-') {
            ++pos;
            int offset_hours = 0, offset_minutes = 0;
            if (!parse_digits(text, pos, 2, offset_hours)) return 0;
            pos += 2;
            if (pos < text.size() && text[pos] == ':') ++pos;
            if (!parse_digits(text, pos, 2, offset_minutes)) return 0;
            pos += 2;
            offset_seconds = (offset_hours * 3600 + offset_minutes * 60) * (zone == '+' ? 1 : -1);
        } else {
            return 0;
        }
    }
    if (pos != text.size()) return 0;
    long long days = days_from_civil(year, static_cast<unsigned>(month), static_cast<unsigned>(day));
    long long epoch = days * 86400LL + hour * 3600LL + minute * 60LL + second - offset_seconds;
    if (ok) *ok = true;
    return epoch;
}

std::string iso8601_utc(long long epoch_seconds) {
    long long days = epoch_seconds / 86400;
    long long remainder = epoch_seconds % 86400;
    if (remainder < 0) {
        remainder += 86400;
        --days;
    }
    int year = 0;
    unsigned month = 0, day = 0;
    civil_from_days(days, year, month, day);
    int hour = static_cast<int>(remainder / 3600);
    int minute = static_cast<int>((remainder % 3600) / 60);
    int second = static_cast<int>(remainder % 60);
    char buffer[32];
    std::snprintf(buffer, sizeof(buffer), "%04d-%02u-%02uT%02d:%02d:%02dZ",
                  year, month, day, hour, minute, second);
    return buffer;
}

std::string format_local_datetime(long long epoch_seconds, int utc_offset_minutes) {
    long long local = epoch_seconds + static_cast<long long>(utc_offset_minutes) * 60;
    long long days = local / 86400;
    long long remainder = local % 86400;
    if (remainder < 0) {
        remainder += 86400;
        --days;
    }
    int year = 0;
    unsigned month = 0, day = 0;
    civil_from_days(days, year, month, day);
    int hour = static_cast<int>(remainder / 3600);
    int minute = static_cast<int>((remainder % 3600) / 60);
    char buffer[32];
    std::snprintf(buffer, sizeof(buffer), "%02u.%02u.%04d %02d:%02d",
                  day, month, year, hour, minute);
    return buffer;
}

std::string format_duration(long long seconds) {
    if (seconds < 0) seconds = 0;
    long long minutes = seconds / 60;
    long long hours = minutes / 60;
    long long rest_minutes = minutes % 60;
    long long rest_seconds = seconds % 60;
    char buffer[48];
    if (hours > 0) {
        std::snprintf(buffer, sizeof(buffer), "%lld:%02lld:%02lld",
                      hours, rest_minutes, rest_seconds);
    } else {
        std::snprintf(buffer, sizeof(buffer), "%02lld:%02lld",
                      rest_minutes, rest_seconds);
    }
    return buffer;
}

// --- Tasks ---------------------------------------------------------------

bool is_task_done(const TaskItem& task) {
    return task.status == "done" || task.status == "cancelled";
}

bool task_from_json(const Json& value, TaskItem& task) {
    if (!value.is_object()) return false;
    task.id = value.get_string("id");
    if (task.id.empty()) return false;
    task.title = value.get_string("title");
    task.status = value.get_string("status", "todo");
    task.priority = value.get_string("priority", "medium");
    task.has_due = false;
    task.due_epoch = 0;
    const Json* due = value.get("due_at");
    if (due && due->is_string() && !due->as_string().empty()) {
        bool ok = false;
        long long parsed = parse_iso8601_utc(due->as_string(), &ok);
        if (ok) {
            task.has_due = true;
            task.due_epoch = parsed;
        }
    }
    const Json* estimate = value.get("estimate_minutes");
    task.estimate_minutes = (estimate && estimate->is_number())
                                ? static_cast<int>(estimate->as_int())
                                : -1;
    const Json* updated = value.get("updated_at");
    if (updated && updated->is_string()) {
        task.updated_epoch = parse_iso8601_utc(updated->as_string());
    }
    return true;
}

Json task_to_json(const TaskItem& task) {
    Json value = Json::object();
    value.set("id", Json(task.id));
    value.set("title", Json(task.title));
    value.set("status", Json(task.status));
    value.set("priority", Json(task.priority));
    if (task.has_due) {
        value.set("due_at", Json(iso8601_utc(task.due_epoch)));
    } else {
        value.set("due_at", Json());
    }
    if (task.estimate_minutes >= 0) {
        value.set("estimate_minutes", Json(task.estimate_minutes));
    } else {
        value.set("estimate_minutes", Json());
    }
    value.set("updated_at", Json(iso8601_utc(task.updated_epoch)));
    return value;
}

int priority_weight(const std::string& priority) {
    if (priority == "critical") return 4;
    if (priority == "high") return 3;
    if (priority == "medium") return 2;
    return 1;
}

double urgency_score(const TaskItem& task, long long now) {
    if (!task.has_due) return 0.0;
    double hours = static_cast<double>(task.due_epoch - now) / 3600.0;
    if (hours <= 0.0) return 1.0;
    double value = 1.0 - hours / 168.0;
    return value < 0.0 ? 0.0 : value;
}

double task_score(const TaskItem& task, long long now) {
    if (is_task_done(task)) return 0.0;
    double weight = static_cast<double>(priority_weight(task.priority));
    double urgency = urgency_score(task, now);
    double status_bonus = task.status == "in_progress" ? 10.0 : 0.0;
    double score = 30.0 * (weight / 4.0) + 60.0 * urgency + status_bonus;
    if (score > 100.0) score = 100.0;
    return std::round(score * 10.0) / 10.0;
}

std::vector<TaskItem> sort_tasks_by_urgency(std::vector<TaskItem> tasks, long long now) {
    std::sort(tasks.begin(), tasks.end(),
              [now](const TaskItem& a, const TaskItem& b) {
                  double score_a = task_score(a, now);
                  double score_b = task_score(b, now);
                  if (std::fabs(score_a - score_b) > 0.05) return score_a > score_b;
                  if (a.has_due != b.has_due) return a.has_due;
                  if (a.has_due && a.due_epoch != b.due_epoch) return a.due_epoch < b.due_epoch;
                  return a.title < b.title;
              });
    return tasks;
}

const TaskItem* nearest_deadline_task(const std::vector<TaskItem>& tasks, long long now) {
    (void)now;
    const TaskItem* best = nullptr;
    for (const TaskItem& task : tasks) {
        if (is_task_done(task) || !task.has_due) continue;
        if (!best || task.due_epoch < best->due_epoch) {
            best = &task;
        }
    }
    return best;
}

const TaskItem* recommended_task(const std::vector<TaskItem>& tasks, long long now) {
    const TaskItem* best = nullptr;
    double best_score = -1.0;
    for (const TaskItem& task : tasks) {
        if (is_task_done(task)) continue;
        double score = task_score(task, now);
        if (!best || score > best_score ||
            (std::fabs(score - best_score) < 0.05 && task.has_due &&
             (!best->has_due || task.due_epoch < best->due_epoch))) {
            best = &task;
            best_score = score;
        }
    }
    return best;
}

// --- Timer ---------------------------------------------------------------

const char* timer_state_name(TimerState state) {
    switch (state) {
        case TimerState::Idle: return "idle";
        case TimerState::Running: return "running";
        case TimerState::Paused: return "paused";
    }
    return "idle";
}

bool Timer::select_task(const std::string& task_id, std::string& error) {
    if (state_ != TimerState::Idle) {
        error = "Stop the timer before selecting another task";
        return false;
    }
    if (task_id.empty()) {
        error = "Task id must not be empty";
        return false;
    }
    task_id_ = task_id;
    error.clear();
    return true;
}

bool Timer::start(long long now, std::string& error) {
    if (state_ != TimerState::Idle) {
        error = "Timer is already running or paused";
        return false;
    }
    if (task_id_.empty()) {
        error = "Select a task before starting the timer";
        return false;
    }
    state_ = TimerState::Running;
    session_started_at_ = now;
    segment_started_at_ = now;
    accumulated_seconds_ = 0;
    error.clear();
    return true;
}

bool Timer::pause(long long now, std::string& error) {
    if (state_ != TimerState::Running) {
        error = "Timer is not running";
        return false;
    }
    if (now < segment_started_at_) {
        error = "Clock moved backwards";
        return false;
    }
    accumulated_seconds_ += now - segment_started_at_;
    state_ = TimerState::Paused;
    segment_started_at_ = 0;
    error.clear();
    return true;
}

bool Timer::resume(long long now, std::string& error) {
    if (state_ != TimerState::Paused) {
        error = "Timer is not paused";
        return false;
    }
    state_ = TimerState::Running;
    segment_started_at_ = now;
    error.clear();
    return true;
}

TimerStopResult Timer::stop(long long now) {
    TimerStopResult result;
    if (state_ == TimerState::Idle) {
        result.error = "Timer is not running";
        return result;
    }
    if (state_ == TimerState::Running) {
        if (now < segment_started_at_) {
            result.error = "Clock moved backwards";
            return result;
        }
        accumulated_seconds_ += now - segment_started_at_;
    }
    result.ok = true;
    result.ended_at = now;
    result.duration_seconds = static_cast<int>(accumulated_seconds_);
    // The server validates duration against ended_at - started_at.  Pauses are
    // excluded from active time, so the reported start is the active window.
    result.started_at = now - accumulated_seconds_;
    state_ = TimerState::Idle;
    session_started_at_ = 0;
    segment_started_at_ = 0;
    accumulated_seconds_ = 0;
    return result;
}

long long Timer::elapsed(long long now) const {
    long long value = accumulated_seconds_;
    if (state_ == TimerState::Running && now > segment_started_at_) {
        value += now - segment_started_at_;
    }
    return value < 0 ? 0 : value;
}

void Timer::restore(TimerState state, const std::string& task_id,
                    long long session_started_at, long long segment_started_at,
                    long long accumulated_seconds) {
    state_ = state;
    task_id_ = task_id;
    session_started_at_ = session_started_at;
    segment_started_at_ = segment_started_at;
    accumulated_seconds_ = accumulated_seconds < 0 ? 0 : accumulated_seconds;
}

// --- Offline journal -----------------------------------------------------

std::string make_client_event_id(const std::string& prefix, long long epoch_seconds) {
    static long long counter = 0;
    ++counter;
    char buffer[96];
    std::snprintf(buffer, sizeof(buffer), "%s-%lld-%lld",
                  prefix.c_str(), epoch_seconds, counter);
    return buffer;
}

Json event_to_json(const JournalEvent& event) {
    Json value = Json::object();
    value.set("client_event_id", Json(event.client_event_id));
    value.set("event_type", Json(event.event_type));
    value.set("task_id", event.task_id.empty() ? Json() : Json(event.task_id));
    value.set("occurred_at", Json(iso8601_utc(event.occurred_at)));
    Json payload = Json::object();
    if (event.event_type == "timer_stopped") {
        payload.set("started_at", Json(iso8601_utc(event.started_at)));
        payload.set("ended_at", Json(iso8601_utc(event.ended_at)));
        payload.set("duration_seconds", Json(event.duration_seconds));
    }
    value.set("payload", payload);
    return value;
}

namespace {

Json stored_event_to_json(const JournalEvent& event) {
    Json value = event_to_json(event);
    value.set("started_at", Json(iso8601_utc(event.started_at)));
    value.set("ended_at", Json(iso8601_utc(event.ended_at)));
    value.set("duration_seconds", Json(event.duration_seconds));
    value.set("synced", Json(event.synced));
    value.set("rejected", Json(event.rejected));
    value.set("attempts", Json(event.attempts));
    value.set("last_error", Json(event.last_error));
    return value;
}

}  // namespace

Json events_request_json(const std::vector<JournalEvent>& events) {
    Json root = Json::object();
    Json array = Json::array();
    for (const JournalEvent& event : events) {
        array.push(event_to_json(event));
    }
    root.set("events", array);
    return root;
}

bool Journal::enqueue(const JournalEvent& event, std::string* error) {
    if (event.client_event_id.empty()) {
        if (error) *error = "client_event_id must not be empty";
        return false;
    }
    if (find(event.client_event_id) != nullptr) {
        if (error) *error = "Duplicate client_event_id";
        return false;
    }
    events_.push_back(event);
    if (error) error->clear();
    return true;
}

JournalEvent* Journal::find(const std::string& client_event_id) {
    for (JournalEvent& event : events_) {
        if (event.client_event_id == client_event_id) return &event;
    }
    return nullptr;
}

bool Journal::mark_synced(const std::string& client_event_id) {
    JournalEvent* event = find(client_event_id);
    if (!event) return false;
    event->synced = true;
    event->last_error.clear();
    return true;
}

bool Journal::mark_rejected(const std::string& client_event_id, const std::string& detail) {
    JournalEvent* event = find(client_event_id);
    if (!event) return false;
    event->rejected = true;
    event->last_error = detail;
    return true;
}

bool Journal::mark_attempt(const std::string& client_event_id) {
    JournalEvent* event = find(client_event_id);
    if (!event) return false;
    event->attempts += 1;
    return true;
}

std::vector<JournalEvent> Journal::pending() const {
    std::vector<JournalEvent> result;
    for (const JournalEvent& event : events_) {
        if (!event.synced && !event.rejected) result.push_back(event);
    }
    return result;
}

std::vector<JournalEvent> Journal::all() const {
    return events_;
}

size_t Journal::pending_count() const {
    size_t count = 0;
    for (const JournalEvent& event : events_) {
        if (!event.synced && !event.rejected) ++count;
    }
    return count;
}

void Journal::prune_synced() {
    events_.erase(
        std::remove_if(events_.begin(), events_.end(),
                       [](const JournalEvent& event) { return event.synced; }),
        events_.end());
}

Json Journal::to_json() const {
    Json root = Json::object();
    root.set("version", Json(1));
    Json array = Json::array();
    for (const JournalEvent& event : events_) {
        array.push(stored_event_to_json(event));
    }
    root.set("events", array);
    return root;
}

bool Journal::from_json(const Json& value, std::string* error) {
    if (!value.is_object() || !value.get("events") || !value.get("events")->is_array()) {
        if (error) *error = "Journal must be an object with events array";
        return false;
    }
    events_.clear();
    for (const Json& item : value.get("events")->items()) {
        if (!item.is_object()) continue;
        JournalEvent event;
        event.client_event_id = item.get_string("client_event_id");
        event.event_type = item.get_string("event_type");
        const Json* task = item.get("task_id");
        if (task && task->is_string()) event.task_id = task->as_string();
        event.occurred_at = parse_iso8601_utc(item.get_string("occurred_at"));
        event.started_at = parse_iso8601_utc(item.get_string("started_at"));
        event.ended_at = parse_iso8601_utc(item.get_string("ended_at"));
        event.duration_seconds = static_cast<int>(item.get_int("duration_seconds", 0));
        event.synced = item.get_bool("synced", false);
        event.rejected = item.get_bool("rejected", false);
        event.attempts = static_cast<int>(item.get_int("attempts", 0));
        event.last_error = item.get_string("last_error");
        if (!event.client_event_id.empty() && !event.event_type.empty()) {
            events_.push_back(event);
        }
    }
    if (error) error->clear();
    return true;
}

void Journal::apply_sync_results(const Json& response, std::string* summary) {
    int accepted = 0, duplicate = 0, rejected = 0;
    const Json* results = response.get("results");
    if (results && results->is_array()) {
        for (const Json& item : results->items()) {
            std::string client_id = item.get_string("client_event_id");
            std::string status = item.get_string("status");
            if (status == "accepted") {
                mark_synced(client_id);
                ++accepted;
            } else if (status == "duplicate") {
                mark_synced(client_id);
                ++duplicate;
            } else if (status == "rejected") {
                mark_rejected(client_id, item.get_string("detail", "rejected by server"));
                ++rejected;
            }
        }
    }
    if (summary) {
        char buffer[96];
        std::snprintf(buffer, sizeof(buffer), "accepted=%d duplicate=%d rejected=%d",
                      accepted, duplicate, rejected);
        *summary = buffer;
    }
}

}  // namespace calure
