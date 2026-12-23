#ifndef CALURE_WOKWI
#include "ble_service.h"

namespace calure_fw {

namespace {
const char* kServiceUuid = "6e400001-b5a3-f393-e0a9-e50e24dcca9e";
const char* kStatusUuid = "6e400002-b5a3-f393-e0a9-e50e24dcca9e";
const char* kCommandUuid = "6e400003-b5a3-f393-e0a9-e50e24dcca9e";
}  // namespace

class BleServerCallbacks : public BLEServerCallbacks {
public:
    explicit BleServerCallbacks(BleService* owner) : owner_(owner) {}
    void onConnect(BLEServer* server) override {
        (void)server;
        owner_->handleServerConnect();
    }
    void onDisconnect(BLEServer* server) override {
        owner_->handleServerDisconnect();
        server->startAdvertising();
    }

private:
    BleService* owner_;
};

class BleCommandCallbacks : public BLECharacteristicCallbacks {
public:
    explicit BleCommandCallbacks(BleService* owner) : owner_(owner) {}
    void onWrite(BLECharacteristic* characteristic) override {
        owner_->handleCommandWrite(characteristic);
    }

private:
    BleService* owner_;
};

void BleService::begin(const std::string& deviceName) {
    BLEDevice::init(deviceName);
    BLEServer* server = BLEDevice::createServer();
    server->setCallbacks(new BleServerCallbacks(this));
    BLEService* service = server->createService(kServiceUuid);

    statusCharacteristic_ = service->createCharacteristic(
        kStatusUuid, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
    statusCharacteristic_->addDescriptor(new BLE2902());

    commandCharacteristic_ = service->createCharacteristic(
        kCommandUuid, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
    commandCharacteristic_->setCallbacks(new BleCommandCallbacks(this));

    service->start();
    BLEAdvertising* advertising = BLEDevice::getAdvertising();
    advertising->addServiceUUID(kServiceUuid);
    advertising->setScanResponse(true);
    advertising->setMinPreferred(0x06);
    advertising->setMinPreferred(0x12);
    BLEDevice::startAdvertising();
}

void BleService::setCommandHandler(std::function<void(const std::string&)> handler) {
    handler_ = std::move(handler);
}

void BleService::notifyStatus(const std::string& payload) {
    if (statusCharacteristic_ == nullptr) return;
    statusCharacteristic_->setValue(payload);
    statusCharacteristic_->notify();
    statusCharacteristic_->setValue(payload);
}

void BleService::handleServerConnect() {
    connected_ = true;
}

void BleService::handleServerDisconnect() {
    connected_ = false;
}

void BleService::handleCommandWrite(BLECharacteristic* characteristic) {
    if (characteristic == nullptr || handler_ == nullptr) return;
    std::string command = characteristic->getValue();
    if (!command.empty()) handler_(command);
}

}  // namespace calure_fw
#endif  // CALURE_WOKWI
