/// Unit tests for the portable Calure IoT core (compiled natively with g++).

#include "calure_core.hpp"
#include "json.hpp"

#include <cmath>
#include <iostream>
#include <string>
#include <vector>

using namespace calure;

namespace {

int failures = 0;
int checks = 0;

void check(bool condition, const std::string& name, int line) {
    ++checks;
    if (!condition) {
        ++failures;
        std::cerr << "FAIL line " << line << ": " << name << "\n";
    }
}

#define CHECK(condition) check((condition), #condition, __LINE__)
#define CHECK_NEAR(a, b) check(std::fabs((a) - (b)) < 0.051, #a " ~= " #b, __LINE__)

void section(const std::string& name) {
    std::cout << "[test] " << name << "\n";
}

void test_json() {
    section("JSON parser and serializer");
    std::string error;
    Json parsed = Json::parse(
        R"({"id":"abc","n":42,"ok":true,"arr":[1,"two",null],"text":"\u041a\u0430\u043b\u044c"})",
        &error);
    CHECK(error.empty());
    CHECK(parsed.is_object());
    CHECK(parsed.get_string("id") == "abc");
    CHECK(parsed.get_int("n") == 42);
    CHECK(parsed.get_bool("ok"));
    CHECK(parsed.get("arr") && parsed.get("arr")->is_array());
    CHECK(parsed.get("arr")->items().size() == 3);
    CHECK(parsed.get_string("text") == "Каль");

    Json invalid = Json::parse("{\"broken\":", &error);
    CHECK(!error.empty());
    CHECK(invalid.is_null());

    Json root = Json::object();
    root.set("quote", Json("a\"b\nc"));
    root.set("empty", Json());
    Json array = Json::array();
    array.push(Json(1));
    array.push(Json(false));
    root.set("items", array);
    std::string dumped = root.dump();
    std::string roundtrip_error;
    Json reparsed = Json::parse(dumped, &roundtrip_error);
    CHECK(roundtrip_error.empty());
    CHECK(reparsed.get_string("quote") == "a\"b\nc");
    CHECK(reparsed.get("empty") && reparsed.get("empty")->is_null());
    CHECK(reparsed.get("items") && reparsed.get("items")->items().size() == 2);
    CHECK(json_escape("line\n") == "line\\n");
}

void test_settings() {
    section("Device settings validation and serialization");
    DeviceSettings settings;
    std::string error;
    CHECK(validate_settings(settings, error));
    CHECK(settings.locale == "uk");
    CHECK(settings.work_minutes == 25);

    DeviceSettings invalid = settings;
    invalid.brightness = 0;
    CHECK(!validate_settings(invalid, error));
    CHECK(error.find("brightness") != std::string::npos);

    invalid = settings;
    invalid.work_minutes = 4;
    CHECK(!validate_settings(invalid, error));
    invalid = settings;
    invalid.break_minutes = 61;
    CHECK(!validate_settings(invalid, error));
    invalid = settings;
    invalid.utc_offset_minutes = 999;
    CHECK(!validate_settings(invalid, error));
    invalid = settings;
    invalid.locale = "de";
    CHECK(!validate_settings(invalid, error));
    invalid = settings;
    invalid.sync_interval_seconds = 5;
    CHECK(!validate_settings(invalid, error));
    invalid = settings;
    invalid.display_timeout_seconds = 5;
    CHECK(!validate_settings(invalid, error));

    settings.locale = "en";
    settings.brightness = 80;
    settings.work_minutes = 50;
    settings.buzzer = false;
    Json encoded = settings_to_json(settings);
    DeviceSettings decoded;
    settings_from_json(encoded, decoded);
    CHECK(decoded.locale == "en");
    CHECK(decoded.brightness == 80);
    CHECK(decoded.work_minutes == 50);
    CHECK(!decoded.buzzer);
    CHECK(decoded.break_minutes == 5);

    DeviceSettings partial;
    settings_from_json(Json::parse("{\"work_minutes\":15}"), partial);
    CHECK(partial.work_minutes == 15);
    CHECK(partial.locale == "uk");
}

void test_dates() {
    section("ISO-8601 parsing, local formatting and duration");
    bool ok = false;
    long long utc = parse_iso8601_utc("2026-12-17T12:00:00Z", &ok);
    CHECK(ok);
    CHECK(iso8601_utc(utc) == "2026-12-17T12:00:00Z");

    long long plus = parse_iso8601_utc("2026-12-17T14:00:00+02:00", &ok);
    CHECK(ok);
    CHECK(plus == utc);
    long long compact = parse_iso8601_utc("2026-12-17T07:00:00-0500", &ok);
    CHECK(ok);
    CHECK(compact == utc);
    long long fractional = parse_iso8601_utc("2026-12-17T12:00:00.123456Z", &ok);
    CHECK(ok);
    CHECK(fractional == utc);

    parse_iso8601_utc("17.12.2026", &ok);
    CHECK(!ok);
    parse_iso8601_utc("2026-13-40T12:00:00Z", &ok);
    CHECK(!ok);

    CHECK(format_local_datetime(utc, 120) == "17.12.2026 14:00");
    CHECK(format_local_datetime(utc, -300) == "17.12.2026 07:00");
    CHECK(format_local_datetime(utc, 0) == "17.12.2026 12:00");
    CHECK(format_duration(0) == "00:00");
    CHECK(format_duration(2700) == "45:00");
    CHECK(format_duration(3661) == "1:01:01");
}

void test_tasks() {
    section("Task urgency scoring and nearest deadline");
    const long long now = 1800000000LL;
    TaskItem critical_soon;
    critical_soon.id = "t1";
    critical_soon.title = "Critical soon";
    critical_soon.priority = "critical";
    critical_soon.status = "todo";
    critical_soon.has_due = true;
    critical_soon.due_epoch = now + 2 * 3600;

    TaskItem high_progress;
    high_progress.id = "t2";
    high_progress.title = "High in progress";
    high_progress.priority = "high";
    high_progress.status = "in_progress";
    high_progress.has_due = true;
    high_progress.due_epoch = now + 24 * 3600;

    TaskItem low_no_due;
    low_no_due.id = "t3";
    low_no_due.title = "Low later";
    low_no_due.priority = "low";
    low_no_due.status = "todo";

    TaskItem done;
    done.id = "t4";
    done.title = "Done";
    done.priority = "critical";
    done.status = "done";
    done.has_due = true;
    done.due_epoch = now - 3600;

    CHECK(priority_weight("critical") == 4);
    CHECK(priority_weight("low") == 1);
    CHECK_NEAR(urgency_score(critical_soon, now), 1.0 - 2.0 / 168.0);
    CHECK_NEAR(urgency_score(done, now), 1.0);
    CHECK(task_score(critical_soon, now) > task_score(low_no_due, now));
    CHECK(task_score(high_progress, now) > 45.0);
    CHECK(task_score(critical_soon, now) <= 100.0);

    auto sorted = sort_tasks_by_urgency({low_no_due, done, high_progress, critical_soon}, now);
    CHECK(sorted.front().id == "t1");
    CHECK(sorted.back().id == "t4");

    const TaskItem* nearest = nearest_deadline_task({done, low_no_due, critical_soon, high_progress}, now);
    CHECK(nearest != nullptr && nearest->id == "t1");
    const TaskItem* recommended = recommended_task({done, low_no_due, high_progress, critical_soon}, now);
    CHECK(recommended != nullptr && recommended->id == "t1");

    Json task_json = task_to_json(critical_soon);
    TaskItem parsed;
    CHECK(task_from_json(task_json, parsed));
    CHECK(parsed.id == "t1");
    CHECK(parsed.has_due);
    CHECK(parsed.due_epoch == critical_soon.due_epoch);
    CHECK(parsed.priority == "critical");
}

void test_timer() {
    section("Timer state machine and pause/resume");
    Timer timer;
    std::string error;
    CHECK(!timer.start(1000, error));
    CHECK(timer.state() == TimerState::Idle);

    CHECK(!timer.select_task("", error));
    CHECK(timer.select_task("task-1", error));
    CHECK(timer.start(1000, error));
    CHECK(timer.state() == TimerState::Running);
    CHECK(timer.elapsed(1060) == 60);
    CHECK(!timer.start(1060, error));
    CHECK(timer.pause(1060, error));
    CHECK(timer.state() == TimerState::Paused);
    CHECK(timer.elapsed(1200) == 60);
    CHECK(!timer.pause(1200, error));

    CHECK(timer.resume(1200, error));
    CHECK(timer.state() == TimerState::Running);
    CHECK(timer.elapsed(1230) == 90);
    TimerStopResult result = timer.stop(1230);
    CHECK(result.ok);
    CHECK(result.duration_seconds == 90);
    CHECK(result.ended_at == 1230);
    CHECK(result.started_at == 1140);
    CHECK(timer.state() == TimerState::Idle);
    CHECK(timer.elapsed(2000) == 0);

    CHECK(timer.start(2000, error));
    CHECK(timer.stop(1999).ok == false);
    TimerStopResult immediate = timer.stop(2000);
    CHECK(immediate.ok);
    CHECK(immediate.duration_seconds == 0);

    Timer restored;
    restored.restore(TimerState::Paused, "task-9", 100, 0, 300);
    CHECK(restored.state() == TimerState::Paused);
    CHECK(restored.selected_task() == "task-9");
    CHECK(restored.elapsed(500) == 300);
    CHECK(restored.resume(500, error));
    CHECK(restored.elapsed(530) == 330);
}

void test_journal() {
    section("Offline journal idempotency and protocol JSON");
    Journal journal;
    std::string error;
    JournalEvent stopped;
    stopped.client_event_id = "evt-stop-1";
    stopped.event_type = "timer_stopped";
    stopped.task_id = "task-1";
    stopped.occurred_at = 1800000000LL;
    stopped.started_at = 1799997600LL;
    stopped.ended_at = 1800000000LL;
    stopped.duration_seconds = 2400;
    CHECK(journal.enqueue(stopped, &error));
    CHECK(!journal.enqueue(stopped, &error));

    JournalEvent selected;
    selected.client_event_id = "evt-select-1";
    selected.event_type = "task_selected";
    selected.task_id = "task-1";
    selected.occurred_at = 1799997500LL;
    CHECK(journal.enqueue(selected, &error));
    CHECK(journal.size() == 2);
    CHECK(journal.pending_count() == 2);
    CHECK(journal.mark_attempt("evt-stop-1"));
    CHECK(journal.find("evt-stop-1")->attempts == 1);

    Json request = events_request_json(journal.pending());
    const Json* events = request.get("events");
    CHECK(events && events->is_array() && events->items().size() == 2);
    const Json& payload = events->items()[0].get("payload")->members().at("duration_seconds");
    CHECK(payload.as_int() == 2400);
    CHECK(events->items()[0].get("payload")->get_string("started_at") ==
          iso8601_utc(stopped.started_at));
    CHECK(events->items()[1].get("payload")->is_object());

    Json stored = journal.to_json();
    std::string parse_error;
    Json reparsed_json = Json::parse(stored.dump(), &parse_error);
    CHECK(parse_error.empty());
    Journal restored;
    CHECK(restored.from_json(reparsed_json, &parse_error));
    CHECK(restored.size() == 2);
    CHECK(restored.find("evt-stop-1")->duration_seconds == 2400);
    CHECK(restored.find("evt-stop-1")->attempts == 1);

    Json response = Json::parse(
        R"({"results":[{"client_event_id":"evt-stop-1","status":"accepted","session_id":"s1"},{"client_event_id":"evt-select-1","status":"duplicate"}]})",
        &parse_error);
    std::string summary;
    restored.apply_sync_results(response, &summary);
    CHECK(summary == "accepted=1 duplicate=1 rejected=0");
    CHECK(restored.find("evt-stop-1")->synced);
    CHECK(restored.find("evt-select-1")->synced);
    CHECK(restored.pending_count() == 0);
    restored.prune_synced();
    CHECK(restored.size() == 0);

    Journal rejected_journal;
    JournalEvent rejected;
    rejected.client_event_id = "evt-bad-1";
    rejected.event_type = "timer_stopped";
    rejected.task_id = "task-404";
    rejected.occurred_at = 1800000000LL;
    rejected_journal.enqueue(rejected);
    Json rejection = Json::parse(
        R"({"results":[{"client_event_id":"evt-bad-1","status":"rejected","detail":"Task does not belong to the device team"}]})",
        &parse_error);
    rejected_journal.apply_sync_results(rejection, &summary);
    CHECK(rejected_journal.find("evt-bad-1")->rejected);
    CHECK(rejected_journal.find("evt-bad-1")->last_error.find("Task") != std::string::npos);
    CHECK(rejected_journal.pending_count() == 0);
    rejected_journal.prune_synced();
    CHECK(rejected_journal.size() == 1);

    std::string id1 = make_client_event_id("unit", 1800000000LL);
    std::string id2 = make_client_event_id("unit", 1800000000LL);
    CHECK(id1 != id2);
    CHECK(id1.rfind("unit-1800000000-", 0) == 0);
}

void test_server_payloads() {
    section("Server payload parsing");
    std::string error;
    Json tasks = Json::parse(
        R"({"server_time":"2026-12-17T12:00:00Z","team_id":"team-1","device_id":"dev-1",
            "settings":{"locale":"en","work_minutes":50,"brightness":80},
            "tasks":[{"id":"11111111-1111-1111-1111-111111111111","title":"Lab 3 report",
                      "status":"todo","priority":"high","estimate_minutes":90,
                      "due_at":"2026-12-18T18:00:00Z","updated_at":"2026-12-17T10:00:00Z"}],
            "nearest_deadline_at":"2026-12-18T18:00:00Z"})",
        &error);
    CHECK(error.empty());
    TaskItem task;
    CHECK(task_from_json(tasks.get("tasks")->items()[0], task));
    CHECK(task.title == "Lab 3 report");
    CHECK(task.has_due);
    CHECK(task.due_epoch == parse_iso8601_utc("2026-12-18T18:00:00Z"));
    CHECK(task.estimate_minutes == 90);
    DeviceSettings settings;
    settings_from_json(*tasks.get("settings"), settings);
    CHECK(settings.locale == "en");
    CHECK(settings.work_minutes == 50);
    CHECK(settings.break_minutes == 5);
}

}  // namespace

int main() {
    test_json();
    test_settings();
    test_dates();
    test_tasks();
    test_timer();
    test_journal();
    test_server_payloads();
    std::cout << "\n" << (checks - failures) << "/" << checks << " checks passed";
    if (failures > 0) {
        std::cout << " (" << failures << " FAILED)\n";
        return 1;
    }
    std::cout << ". ALL TESTS PASSED\n";
    return 0;
}
