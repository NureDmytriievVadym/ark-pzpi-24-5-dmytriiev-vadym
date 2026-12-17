#pragma once

#include <Preferences.h>
#include <string>

#include "calure_core.hpp"

namespace calure_fw {

struct PersistedConfig {
    calure::DeviceSettings settings;
    std::string wifi_ssid;
    std::string wifi_password;
    std::string server_url;
    std::string device_token;
    std::string device_id;
    std::string team_id;
    std::string device_name;
    std::string serial_number;
    bool paired = false;
};

class ConfigStore {
public:
    bool begin();
    void load(PersistedConfig& config);
    void save(const PersistedConfig& config);
    void saveSettings(const calure::DeviceSettings& settings);
    void savePairing(const PersistedConfig& config);
    void saveWifi(const std::string& ssid, const std::string& password);
    void saveServerUrl(const std::string& url);
    void clearPairing();

private:
    Preferences prefs_;
};

}  // namespace calure_fw
