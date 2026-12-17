/// Portable Calure IoT core: settings, task scoring, timer state machine and offline journal.
#pragma once

#include "json.hpp"

#include <cstddef>
#include <string>
#include <vector>

namespace calure {

struct DeviceSettings {
    std::string locale = "uk";
    std::string timezone = "Europe/Kyiv";
    int utc_offset_minutes = 120;
    int brightness = 60;
    int work_minutes = 25;
    int break_minutes = 5;
    int sync_interval_seconds = 30;
    int display_timeout_seconds = 60;
    bool buzzer = true;
};

bool validate_settings(const DeviceSettings& settings, std::string& error);
Json settings_to_json(const DeviceSettings& settings);
void settings_from_json(const Json& value, DeviceSettings& settings);

long long parse_iso8601_utc(const std::string& text, bool* ok = nullptr);
std::string iso8601_utc(long long epoch_seconds);
std::string format_local_datetime(long long epoch_seconds, int utc_offset_minutes);
std::string format_duration(long long seconds);

struct TaskItem {
    std::string id;
    std::string title;
    std::string status = "todo";
    std::string priority = "medium";
    bool has_due = false;
    long long due_epoch = 0;
    int estimate_minutes = -1;
    long long updated_epoch = 0;
};

bool task_from_json(const Json& value, TaskItem& task);
Json task_to_json(const TaskItem& task);
int priority_weight(const std::string& priority);
double urgency_score(const TaskItem& task, long long now);
double task_score(const TaskItem& task, long long now);
std::vector<TaskItem> sort_tasks_by_urgency(std::vector<TaskItem> tasks, long long now);
const TaskItem* nearest_deadline_task(const std::vector<TaskItem>& tasks, long long now);
const TaskItem* recommended_task(const std::vector<TaskItem>& tasks, long long now);
bool is_task_done(const TaskItem& task);

enum class TimerState { Idle, Running, Paused };
const char* timer_state_name(TimerState state);

struct TimerStopResult {
    bool ok = false;
    std::string error;
    long long started_at = 0;
    long long ended_at = 0;
    int duration_seconds = 0;
};

class Timer {
public:
    bool select_task(const std::string& task_id, std::string& error);
    const std::string& selected_task() const { return task_id_; }
    TimerState state() const { return state_; }
    bool start(long long now, std::string& error);
    bool pause(long long now, std::string& error);
    bool resume(long long now, std::string& error);
    TimerStopResult stop(long long now);
    long long elapsed(long long now) const;
    long long session_started_at() const { return session_started_at_; }
    long long segment_started_at() const { return segment_started_at_; }
    long long accumulated_seconds() const { return accumulated_seconds_; }
    void restore(TimerState state, const std::string& task_id,
                 long long session_started_at, long long segment_started_at,
                 long long accumulated_seconds);

private:
    TimerState state_ = TimerState::Idle;
    std::string task_id_;
    long long session_started_at_ = 0;
    long long segment_started_at_ = 0;
    long long accumulated_seconds_ = 0;
};

struct JournalEvent {
    std::string client_event_id;
    std::string event_type;
    std::string task_id;
    long long occurred_at = 0;
    long long started_at = 0;
    long long ended_at = 0;
    int duration_seconds = 0;
    bool synced = false;
    bool rejected = false;
    int attempts = 0;
    std::string last_error;
};

std::string make_client_event_id(const std::string& prefix, long long epoch_seconds);
Json event_to_json(const JournalEvent& event);
Json events_request_json(const std::vector<JournalEvent>& events);

class Journal {
public:
    bool enqueue(const JournalEvent& event, std::string* error = nullptr);
    bool mark_synced(const std::string& client_event_id);
    bool mark_rejected(const std::string& client_event_id, const std::string& detail);
    bool mark_attempt(const std::string& client_event_id);
    std::vector<JournalEvent> pending() const;
    std::vector<JournalEvent> all() const;
    JournalEvent* find(const std::string& client_event_id);
    size_t size() const { return events_.size(); }
    size_t pending_count() const;
    void prune_synced();
    void clear() { events_.clear(); }
    Json to_json() const;
    bool from_json(const Json& value, std::string* error = nullptr);
    void apply_sync_results(const Json& response, std::string* summary = nullptr);

private:
    std::vector<JournalEvent> events_;
};

}  // namespace calure
