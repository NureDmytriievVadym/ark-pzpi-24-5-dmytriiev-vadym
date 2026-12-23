#include "ui_display.h"

#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

#include <vector>

#include "board_config.h"
#include "cyrillic_font.h"

namespace calure_fw {

namespace {
Adafruit_SSD1306 display(kDisplayWidth, kDisplayHeight, &Wire, -1);

constexpr size_t kGlyphWidth = 8;
constexpr size_t kMaxLineChars = kDisplayWidth / kGlyphWidth;

const Utf8Glyph* findGlyph(uint16_t codepoint) {
    size_t low = 0;
    size_t high = kUtf8GlyphCount;
    while (low < high) {
        const size_t mid = low + (high - low) / 2;
        if (kUtf8Glyphs[mid].codepoint < codepoint) {
            low = mid + 1;
        } else {
            high = mid;
        }
    }
    if (low < kUtf8GlyphCount && kUtf8Glyphs[low].codepoint == codepoint) {
        return &kUtf8Glyphs[low];
    }
    return nullptr;
}

uint16_t decodeUtf8(const std::string& text, size_t& index) {
    const uint8_t first = static_cast<uint8_t>(text[index++]);
    if (first < 0x80) return first;
    auto continuation = [&](size_t offset) -> bool {
        if (index + offset >= text.size()) return false;
        return (static_cast<uint8_t>(text[index + offset]) & 0xC0) == 0x80;
    };
    if ((first & 0xE0) == 0xC0 && continuation(0)) {
        const uint16_t cp = ((first & 0x1F) << 6) |
                            (static_cast<uint8_t>(text[index]) & 0x3F);
        index += 1;
        return cp >= 0x80 ? cp : '?';
    }
    if ((first & 0xF0) == 0xE0 && continuation(0) && continuation(1)) {
        const uint16_t cp = ((first & 0x0F) << 12) |
                            ((static_cast<uint8_t>(text[index]) & 0x3F) << 6) |
                            (static_cast<uint8_t>(text[index + 1]) & 0x3F);
        index += 2;
        return cp >= 0x800 ? cp : '?';
    }
    if ((first & 0xF8) == 0xF0 && continuation(0) && continuation(1) &&
        continuation(2)) {
        index += 3;
        return '?';
    }
    return '?';
}

uint16_t normalizeCodepoint(uint16_t cp) {
    switch (cp) {
        case 0x00A0:
        case 0x202F:
            return ' ';
        case 0x2013:
        case 0x2014:
            return '-';
        case 0x2018:
        case 0x2019:
        case 0x02BC:
            return '\'';
        case 0x00AB:
        case 0x00BB:
            return '"';
        case 0x2116:
            return '#';
        default:
            return cp;
    }
}

void drawUtf8Line(int16_t x, int16_t y, const std::string& text,
                  size_t maxChars) {
    if (text.empty()) return;
    std::vector<uint16_t> codepoints;
    codepoints.reserve(maxChars + 1);
    size_t index = 0;
    while (index < text.size()) {
        codepoints.push_back(normalizeCodepoint(decodeUtf8(text, index)));
    }
    if (codepoints.size() > maxChars) {
        codepoints.resize(maxChars);
        codepoints.back() = '~';
    }
    for (size_t i = 0; i < codepoints.size(); ++i) {
        const Utf8Glyph* glyph = findGlyph(codepoints[i]);
        if (glyph == nullptr) glyph = findGlyph('?');
        if (glyph == nullptr) continue;
        display.drawBitmap(x + static_cast<int16_t>(i * kGlyphWidth), y,
                           glyph->rows, kGlyphWidth, 8, SSD1306_WHITE);
    }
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

    drawUtf8Line(0, 34, taskTitle.empty() ? "No task selected" : taskTitle,
                 kMaxLineChars);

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
    drawUtf8Line(0, 18, line1, kMaxLineChars);
    drawUtf8Line(0, 36, line2, kMaxLineChars);
    display.display();
}

}  // namespace calure_fw
