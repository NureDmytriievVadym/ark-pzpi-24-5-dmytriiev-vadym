/// HTTP transport used by the host simulator (curl-based, no extra C++ deps).
#pragma once

#include <string>

#include "http_types.hpp"

namespace calure {

struct TransportOptions {
    std::string base_url = "http://127.0.0.1:8000";
    bool insecure_tls = false;
    int timeout_seconds = 10;
};

class HttpTransport {
public:
    explicit HttpTransport(TransportOptions options);

    HttpResponse request(const std::string& method, const std::string& path,
                         const std::string& token = "",
                         const std::string& body = "");

    void set_network_enabled(bool enabled) { network_enabled_ = enabled; }
    bool network_enabled() const { return network_enabled_; }
    const std::string& base_url() const { return options_.base_url; }
    bool insecure_tls() const { return options_.insecure_tls; }
    void set_insecure_tls(bool value) { options_.insecure_tls = value; }

private:
    TransportOptions options_;
    bool network_enabled_ = true;
};

}  // namespace calure
