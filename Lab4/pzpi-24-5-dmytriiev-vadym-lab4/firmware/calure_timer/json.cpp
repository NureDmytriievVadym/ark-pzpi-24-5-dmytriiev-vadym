#include "json.hpp"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace calure {

namespace {

class Parser {
public:
    Parser(const std::string& text, std::string* error)
        : text_(text), error_(error) {}

    bool parse(Json& out) {
        skip_ws();
        if (!parse_value(out)) return false;
        skip_ws();
        if (pos_ != text_.size()) {
            fail("Unexpected trailing characters");
            return false;
        }
        return true;
    }

private:
    const std::string& text_;
    std::string* error_;
    size_t pos_ = 0;

    void fail(const char* message) {
        if (error_ && error_->empty()) {
            *error_ = std::string(message) + " at offset " + std::to_string(pos_);
        }
    }

    void skip_ws() {
        while (pos_ < text_.size()) {
            char c = text_[pos_];
            if (c == ' ' || c == '\n' || c == '\r' || c == '\t') {
                ++pos_;
            } else {
                break;
            }
        }
    }

    bool parse_value(Json& out) {
        skip_ws();
        if (pos_ >= text_.size()) {
            fail("Unexpected end of input");
            return false;
        }
        char c = text_[pos_];
        if (c == '{') return parse_object(out);
        if (c == '[') return parse_array(out);
        if (c == '"') {
            std::string value;
            if (!parse_string(value)) return false;
            out = Json(value);
            return true;
        }
        if (c == 't' && text_.compare(pos_, 4, "true") == 0) {
            pos_ += 4;
            out = Json(true);
            return true;
        }
        if (c == 'f' && text_.compare(pos_, 5, "false") == 0) {
            pos_ += 5;
            out = Json(false);
            return true;
        }
        if (c == 'n' && text_.compare(pos_, 4, "null") == 0) {
            pos_ += 4;
            out = Json();
            return true;
        }
        return parse_number(out);
    }

    bool parse_object(Json& out) {
        out = Json::object();
        ++pos_;  // {
        skip_ws();
        if (pos_ < text_.size() && text_[pos_] == '}') {
            ++pos_;
            return true;
        }
        while (pos_ < text_.size()) {
            skip_ws();
            if (pos_ >= text_.size() || text_[pos_] != '"') {
                fail("Expected object key");
                return false;
            }
            std::string key;
            if (!parse_string(key)) return false;
            skip_ws();
            if (pos_ >= text_.size() || text_[pos_] != ':') {
                fail("Expected ':' after key");
                return false;
            }
            ++pos_;
            Json value;
            if (!parse_value(value)) return false;
            out.set(key, value);
            skip_ws();
            if (pos_ < text_.size() && text_[pos_] == ',') {
                ++pos_;
                continue;
            }
            if (pos_ < text_.size() && text_[pos_] == '}') {
                ++pos_;
                return true;
            }
            fail("Expected ',' or '}'");
            return false;
        }
        fail("Unterminated object");
        return false;
    }

    bool parse_array(Json& out) {
        out = Json::array();
        ++pos_;  // [
        skip_ws();
        if (pos_ < text_.size() && text_[pos_] == ']') {
            ++pos_;
            return true;
        }
        while (pos_ < text_.size()) {
            Json value;
            if (!parse_value(value)) return false;
            out.push(value);
            skip_ws();
            if (pos_ < text_.size() && text_[pos_] == ',') {
                ++pos_;
                continue;
            }
            if (pos_ < text_.size() && text_[pos_] == ']') {
                ++pos_;
                return true;
            }
            fail("Expected ',' or ']'");
            return false;
        }
        fail("Unterminated array");
        return false;
    }

    static void append_utf8(std::string& out, unsigned int code_point) {
        if (code_point <= 0x7F) {
            out.push_back(static_cast<char>(code_point));
        } else if (code_point <= 0x7FF) {
            out.push_back(static_cast<char>(0xC0 | ((code_point >> 6) & 0x1F)));
            out.push_back(static_cast<char>(0x80 | (code_point & 0x3F)));
        } else if (code_point <= 0xFFFF) {
            out.push_back(static_cast<char>(0xE0 | ((code_point >> 12) & 0x0F)));
            out.push_back(static_cast<char>(0x80 | ((code_point >> 6) & 0x3F)));
            out.push_back(static_cast<char>(0x80 | (code_point & 0x3F)));
        } else {
            out.push_back(static_cast<char>(0xF0 | ((code_point >> 18) & 0x07)));
            out.push_back(static_cast<char>(0x80 | ((code_point >> 12) & 0x3F)));
            out.push_back(static_cast<char>(0x80 | ((code_point >> 6) & 0x3F)));
            out.push_back(static_cast<char>(0x80 | (code_point & 0x3F)));
        }
    }

    bool parse_hex4(unsigned int& value) {
        if (pos_ + 4 > text_.size()) {
            fail("Incomplete unicode escape");
            return false;
        }
        value = 0;
        for (int i = 0; i < 4; ++i) {
            char c = text_[pos_++];
            value <<= 4;
            if (c >= '0' && c <= '9') value |= static_cast<unsigned int>(c - '0');
            else if (c >= 'a' && c <= 'f') value |= static_cast<unsigned int>(c - 'a' + 10);
            else if (c >= 'A' && c <= 'F') value |= static_cast<unsigned int>(c - 'A' + 10);
            else {
                fail("Invalid unicode escape");
                return false;
            }
        }
        return true;
    }

    bool parse_string(std::string& out) {
        ++pos_;  // opening quote
        out.clear();
        while (pos_ < text_.size()) {
            unsigned char c = static_cast<unsigned char>(text_[pos_++]);
            if (c == '"') return true;
            if (c == '\\') {
                if (pos_ >= text_.size()) {
                    fail("Unterminated escape");
                    return false;
                }
                char esc = text_[pos_++];
                switch (esc) {
                    case '"': out.push_back('"'); break;
                    case '\\': out.push_back('\\'); break;
                    case '/': out.push_back('/'); break;
                    case 'b': out.push_back('\b'); break;
                    case 'f': out.push_back('\f'); break;
                    case 'n': out.push_back('\n'); break;
                    case 'r': out.push_back('\r'); break;
                    case 't': out.push_back('\t'); break;
                    case 'u': {
                        unsigned int code = 0;
                        if (!parse_hex4(code)) return false;
                        if (code >= 0xD800 && code <= 0xDBFF &&
                            pos_ + 6 <= text_.size() && text_[pos_] == '\\' &&
                            text_[pos_ + 1] == 'u') {
                            pos_ += 2;
                            unsigned int low = 0;
                            if (!parse_hex4(low)) return false;
                            if (low >= 0xDC00 && low <= 0xDFFF) {
                                code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
                            }
                        }
                        append_utf8(out, code);
                        break;
                    }
                    default:
                        fail("Invalid escape sequence");
                        return false;
                }
            } else {
                out.push_back(static_cast<char>(c));
            }
        }
        fail("Unterminated string");
        return false;
    }

    bool parse_number(Json& out) {
        size_t start = pos_;
        if (pos_ < text_.size() && text_[pos_] == '-') ++pos_;
        bool digits = false;
        while (pos_ < text_.size() && text_[pos_] >= '0' && text_[pos_] <= '9') {
            ++pos_;
            digits = true;
        }
        if (pos_ < text_.size() && text_[pos_] == '.') {
            ++pos_;
            while (pos_ < text_.size() && text_[pos_] >= '0' && text_[pos_] <= '9') {
                ++pos_;
                digits = true;
            }
        }
        if (pos_ < text_.size() && (text_[pos_] == 'e' || text_[pos_] == 'E')) {
            ++pos_;
            if (pos_ < text_.size() && (text_[pos_] == '+' || text_[pos_] == '-')) ++pos_;
            while (pos_ < text_.size() && text_[pos_] >= '0' && text_[pos_] <= '9') ++pos_;
        }
        if (!digits) {
            fail("Invalid number");
            return false;
        }
        std::string token = text_.substr(start, pos_ - start);
        char* end = nullptr;
        double value = std::strtod(token.c_str(), &end);
        if (end == token.c_str() || *end != '\0') {
            fail("Invalid number");
            return false;
        }
        out = Json(value);
        return true;
    }
};

}  // namespace

std::string json_escape(const std::string& text) {
    std::string out;
    out.reserve(text.size() + 8);
    for (unsigned char c : text) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\b': out += "\\b"; break;
            case '\f': out += "\\f"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c < 0x20) {
                    char buffer[8];
                    std::snprintf(buffer, sizeof(buffer), "\\u%04x", c);
                    out += buffer;
                } else {
                    out.push_back(static_cast<char>(c));
                }
        }
    }
    return out;
}

const std::string& Json::as_string() const {
    static const std::string empty;
    return type_ == Type::String ? string_ : empty;
}

const Json* Json::get(const std::string& key) const {
    if (type_ != Type::Object) return nullptr;
    auto it = object_.find(key);
    return it == object_.end() ? nullptr : &it->second;
}

std::string Json::get_string(const std::string& key, const std::string& fallback) const {
    const Json* value = get(key);
    return value && value->is_string() ? value->string_ : fallback;
}

double Json::get_number(const std::string& key, double fallback) const {
    const Json* value = get(key);
    return value && value->is_number() ? value->number_ : fallback;
}

long long Json::get_int(const std::string& key, long long fallback) const {
    const Json* value = get(key);
    return value && value->is_number() ? static_cast<long long>(value->number_) : fallback;
}

bool Json::get_bool(const std::string& key, bool fallback) const {
    const Json* value = get(key);
    return value && value->is_bool() ? value->bool_ : fallback;
}

bool Json::has(const std::string& key) const {
    return type_ == Type::Object && object_.find(key) != object_.end();
}

void Json::set(const std::string& key, Json value) {
    if (type_ != Type::Object) {
        type_ = Type::Object;
        object_.clear();
    }
    object_[key] = std::move(value);
}

void Json::push(Json value) {
    if (type_ != Type::Array) {
        type_ = Type::Array;
        array_.clear();
    }
    array_.push_back(std::move(value));
}

Json Json::parse(const std::string& text, std::string* error) {
    if (error) error->clear();
    Json result;
    Parser parser(text, error);
    if (!parser.parse(result)) return Json();
    return result;
}

void Json::dump_to(std::string& out) const {
    switch (type_) {
        case Type::Null:
            out += "null";
            break;
        case Type::Bool:
            out += bool_ ? "true" : "false";
            break;
        case Type::Number: {
            if (std::isfinite(number_) && std::floor(number_) == number_ &&
                std::fabs(number_) < 9.0e15) {
                out += std::to_string(static_cast<long long>(number_));
            } else {
                char buffer[40];
                std::snprintf(buffer, sizeof(buffer), "%.15g", number_);
                out += buffer;
            }
            break;
        }
        case Type::String:
            out += '"';
            out += json_escape(string_);
            out += '"';
            break;
        case Type::Array:
            out += '[';
            for (size_t i = 0; i < array_.size(); ++i) {
                if (i) out += ',';
                array_[i].dump_to(out);
            }
            out += ']';
            break;
        case Type::Object: {
            out += '{';
            bool first = true;
            for (const auto& entry : object_) {
                if (!first) out += ',';
                first = false;
                out += '"';
                out += json_escape(entry.first);
                out += "\":";
                entry.second.dump_to(out);
            }
            out += '}';
            break;
        }
    }
}

std::string Json::dump() const {
    std::string out;
    dump_to(out);
    return out;
}

}  // namespace calure
