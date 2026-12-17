#include "http_transport.h"

#include <Arduino.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>

namespace calure_fw {

calure::HttpResponse Esp32HttpTransport::request(const std::string& method,
                                                 const std::string& path,
                                                 const std::string& token,
                                                 const std::string& body) {
    calure::HttpResponse response;
    if (WiFi.status() != WL_CONNECTED) {
        response.error = "WiFi is not connected";
        return response;
    }
    WiFiClientSecure client;
    if (insecureTls_ || rootCa_ == nullptr) {
        client.setInsecure();
    } else {
        client.setCACert(rootCa_);
    }
    HTTPClient http;
    std::string url = baseUrl_;
    if (!url.empty() && url.back() == '/') url.pop_back();
    url += path;
    if (!http.begin(client, url.c_str())) {
        response.error = "HTTPClient.begin failed";
        return response;
    }
    http.setTimeout(10000);
    http.addHeader("Content-Type", "application/json");
    if (!token.empty()) {
        http.addHeader("Authorization", String("Bearer ") + token.c_str());
    }
    int status = http.sendRequest(method.c_str(), String(body.c_str()));
    if (status < 0) {
        response.error = std::string("HTTP request failed: ") + HTTPClient::errorToString(status).c_str();
        http.end();
        return response;
    }
    response.status = status;
    String payload = http.getString();
    response.body = std::string(payload.c_str());
    http.end();
    return response;
}

}  // namespace calure_fw
