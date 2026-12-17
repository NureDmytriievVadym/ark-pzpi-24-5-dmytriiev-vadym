#pragma once

#include <Arduino.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

#include <functional>
#include <string>

namespace calure_fw {

class BleService {
public:
    void begin(const std::string& deviceName);
    void setCommandHandler(std::function<void(const std::string&)> handler);
    void notifyStatus(const std::string& payload);
    bool isConnected() const { return connected_; }

private:
    friend class BleServerCallbacks;
    friend class BleCommandCallbacks;

    void handleServerConnect();
    void handleServerDisconnect();
    void handleCommandWrite(BLECharacteristic* characteristic);

    BLECharacteristic* statusCharacteristic_ = nullptr;
    BLECharacteristic* commandCharacteristic_ = nullptr;
    std::function<void(const std::string&)> handler_;
    bool connected_ = false;
};

}  // namespace calure_fw
