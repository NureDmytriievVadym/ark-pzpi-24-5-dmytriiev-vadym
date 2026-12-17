/// Minimal dependency-free JSON parser/serializer shared by firmware and simulator.
#pragma once

#include <map>
#include <string>
#include <vector>

namespace calure {

class Json {
public:
    enum class Type { Null, Bool, Number, String, Array, Object };

    Json() : type_(Type::Null) {}
    explicit Json(bool value) : type_(Type::Bool), bool_(value) {}
    explicit Json(double value) : type_(Type::Number), number_(value) {}
    explicit Json(int value) : type_(Type::Number), number_(value) {}
    explicit Json(long long value) : type_(Type::Number), number_(static_cast<double>(value)) {}
    explicit Json(const std::string& value) : type_(Type::String), string_(value) {}
    explicit Json(const char* value) : type_(Type::String), string_(value ? value : "") {}

    static Json object() { Json value; value.type_ = Type::Object; return value; }
    static Json array() { Json value; value.type_ = Type::Array; return value; }
    static Json parse(const std::string& text, std::string* error = nullptr);

    Type type() const { return type_; }
    bool is_null() const { return type_ == Type::Null; }
    bool is_object() const { return type_ == Type::Object; }
    bool is_array() const { return type_ == Type::Array; }
    bool is_string() const { return type_ == Type::String; }
    bool is_number() const { return type_ == Type::Number; }
    bool is_bool() const { return type_ == Type::Bool; }

    bool as_bool(bool fallback = false) const { return type_ == Type::Bool ? bool_ : fallback; }
    double as_number(double fallback = 0.0) const { return type_ == Type::Number ? number_ : fallback; }
    long long as_int(long long fallback = 0) const {
        return type_ == Type::Number ? static_cast<long long>(number_) : fallback;
    }
    const std::string& as_string() const;
    std::string as_string(const std::string& fallback) const {
        return type_ == Type::String ? string_ : fallback;
    }

    const std::vector<Json>& items() const { return array_; }
    std::vector<Json>& items() { return array_; }
    const std::map<std::string, Json>& members() const { return object_; }
    std::map<std::string, Json>& members() { return object_; }

    const Json* get(const std::string& key) const;
    std::string get_string(const std::string& key, const std::string& fallback = "") const;
    double get_number(const std::string& key, double fallback = 0.0) const;
    long long get_int(const std::string& key, long long fallback = 0) const;
    bool get_bool(const std::string& key, bool fallback = false) const;
    bool has(const std::string& key) const;

    void set(const std::string& key, Json value);
    void push(Json value);
    std::string dump() const;

private:
    void dump_to(std::string& out) const;
    Type type_;
    bool bool_ = false;
    double number_ = 0.0;
    std::string string_;
    std::vector<Json> array_;
    std::map<std::string, Json> object_;
};

std::string json_escape(const std::string& text);

}  // namespace calure
