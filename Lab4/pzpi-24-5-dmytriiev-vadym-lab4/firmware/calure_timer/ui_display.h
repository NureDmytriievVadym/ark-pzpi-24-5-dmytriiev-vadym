#pragma once

#include <string>

#include "calure_core.hpp"

namespace calure_fw {

class DisplayUi {
public:
    bool begin();
    void render(const calure::DeviceSettings& settings,
                const calure::Timer& timer,
                const std::string& taskTitle,
                const calure::TaskItem* nearestDeadline,
                long long now,
                bool wifiConnected,
                bool bleConnected,
                bool paired,
                size_t pendingEvents);
    void showMessage(const std::string& line1, const std::string& line2);

private:
    bool ready_ = false;
};

}  // namespace calure_fw
