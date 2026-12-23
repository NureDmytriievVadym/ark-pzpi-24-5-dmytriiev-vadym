#include "ui_display.h"

#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

#include "board_config.h"

namespace calure_fw {

namespace {
Adafruit_SSD1306 display(kDisplayWidth, kDisplayHeight, &Wire, -1);

std::string truncate(const std::string& text, size_t limit) {
    if (text.size() <= limit) return text;
    if (limit <= 1) return text.substr(0, limit);
    return text.substr(0, limit - 1) + "~";
}
}  // namespace

bool DisplayUi::begin() {
    Wire.begin(kI2cSdaPin, kI2cSclPin);
    ready_ = display.begin(SSD1306_SWITCHCAPVCC, kDisplayAddress);
    if (ready_) {
        display.clearDisplay();
        display.setTextColor(SSD1306_WHITE);
        display.setTextSize(1);
        display.setCursor(0, 0);
        display.println("Calure Timer");
        display.println("booting...");
        display.display();
    }
    return ready_;
}

void DisplayUi::render(const calure::DeviceSettings& settings,
                       const calure::Timer& timer,
                       const std::string& taskTitle,
                       const calure::TaskItem* nearestDeadline,
                       long long now,
                       bool wifiConnected,
                       bool bleConnected,
                       bool paired,
                       size_t pendingEvents) {
    if (!ready_) return;
    display.dim(settings.brightness < 35);
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);

    display.setTextSize(1);
    display.setCursor(0, 0);
    display.print("CALure");
    display.setCursor(62, 0);
    display.print(wifiConnected ? "WiFi" : "----");
#ifdef CALURE_WOKWI
    (void)bleConnected;
    display.print(" USB");
#else
    display.print(bleConnected ? " BLE" : " ---");
#endif
    display.print(paired ? " OK" : " NEW");

    display.drawFastHLine(0, 10, kDisplayWidth, SSD1306_WHITE);

    display.setTextSize(2);
    display.setCursor(0, 16);
    display.print(calure::format_duration(timer.elapsed(now)).c_str());

    display.setTextSize(1);
    display.setCursor(82, 17);
    if (timer.state() == calure::TimerState::Running) display.print("RUN");
    else if (timer.state() == calure::TimerState::Paused) display.print("PAUSE");
    else display.print("IDLE");

    display.setCursor(0, 34);
    display.print(truncate(taskTitle.empty() ? "No task selected" : taskTitle, 21).c_str());

    display.setCursor(0, 46);
    if (nearestDeadline != nullptr && nearestDeadline->has_due) {
        bool overdue = nearestDeadline->due_epoch < now;
        display.print(overdue ? "OVERDUE " : "Due ");
        display.print(calure::format_local_datetime(
                          nearestDeadline->due_epoch, settings.utc_offset_minutes)
                          .substr(0, 11)
                          .c_str());
    } else {
        display.print("No deadline");
    }

    display.setCursor(0, 56);
    display.print("queue:");
    display.print(static_cast<unsigned int>(pendingEvents));
    display.print(" ");
    display.print(settings.locale.c_str());
    display.display();
}

void DisplayUi::showMessage(const std::string& line1, const std::string& line2) {
    if (!ready_) return;
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 18);
    display.println(line1.c_str());
    display.setCursor(0, 36);
    display.println(line2.c_str());
    display.display();
}

}  // namespace calure_fw
