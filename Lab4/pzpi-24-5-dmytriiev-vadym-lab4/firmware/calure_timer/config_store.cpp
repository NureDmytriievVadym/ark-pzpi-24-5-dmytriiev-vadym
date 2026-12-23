#include "config_store.h"

#include "board_config.h"
#include "json.hpp"

namespace calure_fw {

bool ConfigStore::begin() {
    return prefs_.begin("calure", false);
}

static std::string readString(Preferences& prefs, const char* key, const char* fallback = "") {
    if (!prefs.isKey(key)) return std::string(fallback);
    String value = prefs.getString(key, fallback);
    return std::string(value.c_str());
}

void ConfigStore::load(PersistedConfig& config) {
    if (prefs_.isKey("settings")) {
        String raw = prefs_.getString("settings", "{}");
        std::string error;
        calure::Json parsed = calure::Json::parse(raw.c_str(), &error);
        if (error.empty()) calure::settings_from_json(parsed, config.settings);
    }
    config.wifi_ssid = readString(prefs_, "wifi_ssid", config.wifi_ssid.c_str());
    config.wifi_password = readString(prefs_, "wifi_pass", config.wifi_password.c_str());
    config.server_url = readString(prefs_, "server_url", kDefaultServerUrl);
    config.device_token = readString(prefs_, "device_token");
    config.device_id = readString(prefs_, "device_id");
    config.team_id = readString(prefs_, "team_id");
    config.device_name = readString(prefs_, "device_name", config.device_name.c_str());
    config.serial_number = readString(prefs_, "serial", config.serial_number.c_str());
    config.paired = prefs_.getBool("paired", false) && !config.device_token.empty();
}

void ConfigStore::save(const PersistedConfig& config) {
    saveSettings(config.settings);
    saveWifi(config.wifi_ssid, config.wifi_password);
    prefs_.putString("server_url", config.server_url.c_str());
    savePairing(config);
}

void ConfigStore::saveSettings(const calure::DeviceSettings& settings) {
    prefs_.putString("settings", calure::settings_to_json(settings).dump().c_str());
}

void ConfigStore::savePairing(const PersistedConfig& config) {
    prefs_.putString("device_token", config.device_token.c_str());
    prefs_.putString("device_id", config.device_id.c_str());
    prefs_.putString("team_id", config.team_id.c_str());
    prefs_.putString("device_name", config.device_name.c_str());
    prefs_.putString("serial", config.serial_number.c_str());
    prefs_.putBool("paired", config.paired);
}

void ConfigStore::saveWifi(const std::string& ssid, const std::string& password) {
    prefs_.putString("wifi_ssid", ssid.c_str());
    prefs_.putString("wifi_pass", password.c_str());
}

void ConfigStore::saveServerUrl(const std::string& url) {
    prefs_.putString("server_url", url.c_str());
}

void ConfigStore::clearPairing() {
    prefs_.remove("device_token");
    prefs_.remove("device_id");
    prefs_.remove("team_id");
    prefs_.putBool("paired", false);
}

}  // namespace calure_fw
