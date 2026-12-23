#pragma once

#include <cstdint>

// ESP32 DevKit pinout used by the Calure timer prototype (Wokwi and hardware).
constexpr int kEncoderPinA = 32;
constexpr int kEncoderPinB = 33;
constexpr int kButtonPin = 27;      // active LOW, INPUT_PULLUP
constexpr int kBuzzerPin = 25;
constexpr int kI2cSdaPin = 21;
constexpr int kI2cSclPin = 22;
constexpr int kDisplayWidth = 128;
constexpr int kDisplayHeight = 64;
constexpr int kDisplayAddress = 0x3C;
constexpr uint8_t kDisplayRotation = 0;

constexpr unsigned long kDebounceMs = 25;
constexpr unsigned long kLongPressMs = 1200;
constexpr unsigned long kDoubleClickMs = 350;
constexpr unsigned long kDisplayRefreshMs = 500;

#ifdef CALURE_WOKWI
// Wokwi ESP32 simulator: virtual Wokwi-GUEST WiFi access point.
static const char* kDefaultWifiSsid = "Wokwi-GUEST";
static const char* kDefaultWifiPassword = "";
constexpr uint8_t kWifiChannel = 6;  // Wokwi-GUEST listens on channel 6
// Local Calure server through the Wokwi private gateway (VS Code extension).
static const char* kDefaultServerUrl = "http://host.wokwi.internal:8000";
#else
// Physical ESP32 DevKit: configure WiFi and server from BLE/serial on first boot.
static const char* kDefaultWifiSsid = "";
static const char* kDefaultWifiPassword = "";
constexpr uint8_t kWifiChannel = 0;  // auto
static const char* kDefaultServerUrl = "http://192.168.1.100:8000";
#endif

static const char* kFirmwareVersion = "1.0.0";
constexpr bool kAllowInsecureTls = true;  // demo/local; set false with root CA in production
