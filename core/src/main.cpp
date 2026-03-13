#include "judge.h"
#include <nlohmann/json.hpp>
#include <iostream>
#include <cstring>
#include <string>
#include <vector>
#include <iomanip>

using json = nlohmann::json;

void printUsage(const char* prog) {
    std::cerr << "Usage: " << prog << " --source <file> --lang <cpp|python> --tests <dir> --time-limit <sec> --memory-limit <MB> [--compiler-flags <flags>]\n";
}

int main(int argc, char* argv[]) {
    std::string sourceFile, lang, testsDir, compilerFlags;
    double timeLimit = 2.0;
    double memoryLimit = 256.0;

    // Простой парсинг аргументов (для продакшена лучше использовать библиотеку)
    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--source") == 0 && i + 1 < argc) {
            sourceFile = argv[++i];
        } else if (strcmp(argv[i], "--lang") == 0 && i + 1 < argc) {
            lang = argv[++i];
        } else if (strcmp(argv[i], "--tests") == 0 && i + 1 < argc) {
            testsDir = argv[++i];
        } else if (strcmp(argv[i], "--time-limit") == 0 && i + 1 < argc) {
            timeLimit = std::stod(argv[++i]);
        } else if (strcmp(argv[i], "--memory-limit") == 0 && i + 1 < argc) {
            memoryLimit = std::stod(argv[++i]);
        } else if (strcmp(argv[i], "--compiler-flags") == 0 && i + 1 < argc) {
            compilerFlags = argv[++i];
        } else {
            printUsage(argv[0]);
            return 1;
        }
    }

    if (sourceFile.empty() || lang.empty() || testsDir.empty()) {
        printUsage(argv[0]);
        return 1;
    }

    TestRunner runner;
    JudgeResult result = runner.runTests(sourceFile, lang, testsDir, timeLimit, memoryLimit, compilerFlags);

    // Формируем JSON
    json j;

    // compilation
    j["compilation"]["success"] = result.compilation.success;
    j["compilation"]["output"] = result.compilation.output;

    // Всегда создаём пустой массив для tests (гарантирует наличие поля даже при пустом списке)
    j["tests"] = json::array();

    // tests
    for (const auto& tr : result.tests) {
        json t;
        t["id"] = tr.id;
        t["verdict"] = tr.verdict;
        t["time"] = tr.time;
        t["memory"] = tr.memory;
        // По желанию добавляем output и expected (можно сделать опционально)
        // Здесь добавим для отладки (в GUI потом пригодится)
        t["output"] = tr.output;
        t["expected"] = tr.expected;
        if (!tr.error.empty()) t["error"] = tr.error;
        j["tests"].push_back(t);
    }

    // summary
    j["summary"]["passed"] = result.summary.passed;
    j["summary"]["total"] = result.summary.total;
    j["summary"]["max_time"] = result.summary.max_time;
    j["summary"]["max_memory"] = result.summary.max_memory;

    std::cout << j.dump(4) << std::endl; // pretty print для наглядности

    return 0;
}