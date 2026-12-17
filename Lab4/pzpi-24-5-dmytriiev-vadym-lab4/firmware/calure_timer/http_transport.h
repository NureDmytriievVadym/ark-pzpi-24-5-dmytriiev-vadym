#pragma once

#include <string>

#include "http_types.hpp"

namespace calure_fw {

class Esp32HttpTransport {
public:
    Esp32HttpTransport(const std::string& baseUrl, bool insecureTls, const char* rootCa = nullptr)
        : baseUrl_(baseUrl), insecureTls_(insecureTls), rootCa_(rootCa) {}

    void setBaseUrl(const std::string& baseUrl) { baseUrl_ = baseUrl; }
    calure::HttpResponse request(const std::string& method, const std::string& path,
                                 const std::string& token = "",
                                 const std::string& body = "");

private:
    std::string baseUrl_;
    bool insecureTls_;
    const char* rootCa_;
};

}  // namespace calure_fw
