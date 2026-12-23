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
    if (offline_) {
        response.error = "Network is disabled (offline demo mode)";
        return response;
    }
    if (WiFi.status() != WL_CONNECTED) {
        response.error = "WiFi is not connected";
        return response;
    }
    std::string url = baseUrl_;
    if (!url.empty() && url.back() == '/') url.pop_back();
    url += path;
    const bool https = url.rfind("https://", 0) == 0;
    WiFiClient plainClient;
    WiFiClientSecure secureClient;
    WiFiClient* client = &plainClient;
    if (https) {
        if (insecureTls_ || rootCa_ == nullptr) {
            secureClient.setInsecure();
        } else {
            secureClient.setCACert(rootCa_);
        }
        client = &secureClient;
    }
    HTTPClient http;
    if (!http.begin(*client, url.c_str())) {
        response.error = "HTTPClient.begin failed";
        return response;
    }
    http.setConnectTimeout(5000);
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
