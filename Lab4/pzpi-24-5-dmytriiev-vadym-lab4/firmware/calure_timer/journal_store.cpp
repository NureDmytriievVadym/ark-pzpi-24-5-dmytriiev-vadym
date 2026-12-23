#include "journal_store.h"

#include <LittleFS.h>
#include <sys/stat.h>

namespace calure_fw {

namespace {
const char* kJournalPath = "/journal.json";
const char* kTasksPath = "/tasks.json";

std::string readTextFile(const char* path) {
    struct stat info {};
    if (stat(path, &info) != 0) return "";
    File file = LittleFS.open(path, "r");
    if (!file) return "";
    std::string content;
    content.reserve(file.size());
    while (file.available()) {
        content.push_back(static_cast<char>(file.read()));
    }
    file.close();
    return content;
}

bool writeTextFile(const char* path, const std::string& content) {
    File file = LittleFS.open(path, "w");
    if (!file) return false;
    size_t written = file.print(content.c_str());
    file.close();
    return written == content.size();
}
}  // namespace

bool loadJournal(calure::Journal& journal) {
    std::string raw = readTextFile(kJournalPath);
    if (raw.empty()) return true;
    std::string error;
    calure::Json parsed = calure::Json::parse(raw, &error);
    if (!error.empty()) return false;
    return journal.from_json(parsed, &error);
}

bool saveJournal(const calure::Journal& journal) {
    return writeTextFile(kJournalPath, journal.to_json().dump());
}

bool loadTasks(std::vector<calure::TaskItem>& tasks) {
    std::string raw = readTextFile(kTasksPath);
    tasks.clear();
    if (raw.empty()) return true;
    std::string error;
    calure::Json parsed = calure::Json::parse(raw, &error);
    if (!error.empty() || !parsed.is_object()) return false;
    const calure::Json* array = parsed.get("tasks");
    if (!array || !array->is_array()) return false;
    for (const calure::Json& item : array->items()) {
        calure::TaskItem task;
        if (calure::task_from_json(item, task)) tasks.push_back(task);
    }
    return true;
}

bool saveTasks(const std::vector<calure::TaskItem>& tasks) {
    calure::Json root = calure::Json::object();
    calure::Json array = calure::Json::array();
    for (const calure::TaskItem& task : tasks) {
        array.push(calure::task_to_json(task));
    }
    root.set("tasks", array);
    return writeTextFile(kTasksPath, root.dump());
}

}  // namespace calure_fw
