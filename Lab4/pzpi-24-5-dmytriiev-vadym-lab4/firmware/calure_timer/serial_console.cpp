#include "serial_console.h"

#include <Arduino.h>

namespace calure_fw {

namespace {
constexpr size_t kMaxLineLength = 240;
}  // namespace

void SerialConsole::begin(unsigned long baud) {
    Serial.begin(baud);
    buffer_.clear();
}

void SerialConsole::setLineHandler(std::function<void(const std::string&)> handler) {
    handler_ = std::move(handler);
}

void SerialConsole::poll() {
    while (Serial.available() > 0) {
        const char value = static_cast<char>(Serial.read());
        if (value == '\r') continue;
        if (value == '\n') {
            std::string line;
            line.swap(buffer_);
            if (!line.empty() && handler_) handler_(line);
            continue;
        }
        if (value == '\b' || value == 0x7F) {
            if (!buffer_.empty()) buffer_.pop_back();
            continue;
        }
        if (buffer_.size() < kMaxLineLength) buffer_.push_back(value);
    }
}

}  // namespace calure_fw
