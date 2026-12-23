/// Reads newline-delimited commands from the ESP32 USB Serial Monitor.
#pragma once

#include <functional>
#include <string>

namespace calure_fw {

class SerialConsole {
public:
    void begin(unsigned long baud = 115200);
    void setLineHandler(std::function<void(const std::string&)> handler);
    void poll();

private:
    std::string buffer_;
    std::function<void(const std::string&)> handler_;
};

}  // namespace calure_fw
