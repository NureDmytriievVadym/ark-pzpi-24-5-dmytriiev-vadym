#pragma once

// ESP32 DevKit pinout used by the Calure timer prototype.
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
constexpr unsigned long kDisplayRefreshMs = 500;

// Used only on first boot; afterwards settings come from NVS/BLE.
static const char* kDefaultServerUrl = "http://192.168.1.100:8000";
static const char* kFirmwareVersion = "1.0.0";
constexpr bool kAllowInsecureTls = true;  // demo/local; set false with root CA in production
