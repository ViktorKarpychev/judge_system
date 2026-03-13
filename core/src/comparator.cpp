#include "judge.h"
#include <sstream>
#include <string>
#include <algorithm>
#include <cctype>

namespace {
    // Удаление пробельных символов в конце строки
    std::string rtrim(const std::string& s) {
        size_t end = s.find_last_not_of(" \t\r\n");
        return (end == std::string::npos) ? "" : s.substr(0, end + 1);
    }

    // Разбиение на строки с удалением пустых в конце
    std::vector<std::string> splitLines(const std::string& text) {
        std::vector<std::string> lines;
        std::istringstream iss(text);
        std::string line;
        while (std::getline(iss, line)) {
            lines.push_back(rtrim(line));
        }
        // Удаляем пустые строки в конце
        while (!lines.empty() && lines.back().empty()) {
            lines.pop_back();
        }
        return lines;
    }
}

bool Comparator::compareOutput(const std::string& actual, const std::string& expected) {
    auto actualLines = splitLines(actual);
    auto expectedLines = splitLines(expected);

    if (actualLines.size() != expectedLines.size())
        return false;

    for (size_t i = 0; i < actualLines.size(); ++i) {
        if (actualLines[i] != expectedLines[i])
            return false;
    }
    return true;
}