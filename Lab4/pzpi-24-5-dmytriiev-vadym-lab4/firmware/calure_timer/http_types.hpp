#pragma once

#include <string>

namespace calure {

struct HttpResponse {
    long status = 0;
    std::string body;
    std::string error;

    bool ok() const { return error.empty() && status >= 200 && status < 300; }
    bool transport_ok() const { return error.empty() && status > 0; }
};

}  // namespace calure
