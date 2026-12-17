#include "host_transport.hpp"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <unistd.h>

namespace calure {

namespace {

std::string shell_quote(const std::string& value) {
    std::string out = "'";
    for (char c : value) {
        if (c == '\'') {
            out += "'\\''";
        } else {
            out += c;
        }
    }
    out += "'";
    return out;
}

}  // namespace

HttpTransport::HttpTransport(TransportOptions options) : options_(std::move(options)) {
    while (!options_.base_url.empty() && options_.base_url.back() == '/') {
        options_.base_url.pop_back();
    }
}

HttpResponse HttpTransport::request(const std::string& method, const std::string& path,
                                    const std::string& token, const std::string& body) {
    HttpResponse response;
    if (!network_enabled_) {
        response.error = "Network is disabled (offline mode). Use 'net on' to restore.";
        return response;
    }
    std::string body_file;
    if (!body.empty()) {
        char name_template[] = "/tmp/calure_http_body_XXXXXX";
        int fd = mkstemp(name_template);
        if (fd < 0) {
            response.error = "Could not create temporary request file";
            return response;
        }
        body_file = name_template;
        size_t written = 0;
        while (written < body.size()) {
            ssize_t result = write(fd, body.data() + written, body.size() - written);
            if (result <= 0) break;
            written += static_cast<size_t>(result);
        }
        close(fd);
    }
    std::string command = "curl -sS --max-time " + std::to_string(options_.timeout_seconds);
    if (options_.insecure_tls) command += " -k";
    command += " -X " + method;
    if (!body.empty()) {
        command += " -H " + shell_quote("Content-Type: application/json");
        command += " --data-binary @" + shell_quote(body_file);
    }
    if (!token.empty()) {
        command += " -H " + shell_quote("Authorization: Bearer " + token);
    }
    command += " -w " + shell_quote("\\n%{http_code}");
    command += " " + shell_quote(options_.base_url + path);
    command += " 2>&1";

    FILE* pipe = popen(command.c_str(), "r");
    if (!pipe) {
        response.error = "Could not start curl";
        if (!body_file.empty()) unlink(body_file.c_str());
        return response;
    }
    std::string output;
    char buffer[4096];
    while (size_t count = fread(buffer, 1, sizeof(buffer), pipe)) {
        output.append(buffer, count);
    }
    int exit_code = pclose(pipe);
    if (!body_file.empty()) unlink(body_file.c_str());
    if (exit_code != 0) {
        std::string detail = output;
        while (!detail.empty() && (detail.back() == '\n' || detail.back() == '\r')) {
            detail.pop_back();
        }
        response.error = detail.empty() ? "curl failed" : detail;
        return response;
    }
    size_t split = output.rfind('\n');
    if (split == std::string::npos) {
        response.error = "Unexpected curl output";
        return response;
    }
    std::string status_text = output.substr(split + 1);
    response.body = output.substr(0, split);
    try {
        response.status = std::stol(status_text);
    } catch (...) {
        response.error = "Could not parse HTTP status: " + status_text;
        response.status = 0;
    }
    return response;
}

}  // namespace calure
