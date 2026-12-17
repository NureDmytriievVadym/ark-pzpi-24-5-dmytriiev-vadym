#pragma once

#include <string>
#include <vector>

#include "calure_core.hpp"

namespace calure_fw {

bool loadJournal(calure::Journal& journal);
bool saveJournal(const calure::Journal& journal);
bool loadTasks(std::vector<calure::TaskItem>& tasks);
bool saveTasks(const std::vector<calure::TaskItem>& tasks);

}  // namespace calure_fw
