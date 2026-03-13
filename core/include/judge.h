#pragma once

// Защита от макросов min/max из windows.h
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>

#include <string>
#include <vector>
#include <chrono>
#include <nlohmann/json.hpp>

using json = nlohmann::json;

struct TestResult {
    std::string id;
    std::string verdict;       // "OK", "WA", "TL", "ML", "RE"
    double time = 0.0;          // в секундах
    double memory = 0.0;        // в МБ
    std::string output;         // stdout программы
    std::string expected;       // ожидаемый вывод (опционально)
    std::string error;          // stderr (если есть)
};

struct CompilationResult {
    bool success = true;
    std::string output;
};

struct JudgeResult {
    CompilationResult compilation;
    std::vector<TestResult> tests;
    struct {
        int passed = 0;
        int total = 0;
        double max_time = 0.0;
        double max_memory = 0.0;
    } summary;
};

class Compiler {
public:
    static CompilationResult compileCpp(const std::string& sourceFile,
                                        const std::string& extraFlags,
                                        const std::string& outputExe);
};

class Runner {
public:
    struct RunResult {
        bool ok = true;          // false если не удалось запустить или превышены лимиты
        std::string verdict;     // пусто, если ok, иначе "TL", "ML", "RE"
        double cpuTime = 0.0;
        double peakMemory = 0.0; // в МБ
        std::string stdoutData;
        std::string stderrData;
        DWORD exitCode = 0;
    };

    static RunResult run(const std::string& commandLine,
                         const std::string& inputData,
                         double timeLimitSec,
                         double memoryLimitMB,
                         const std::string& workDir = "");
};

class Comparator {
public:
    static bool compareOutput(const std::string& actual, const std::string& expected);
};

class TestRunner {
public:
    JudgeResult runTests(const std::string& sourceFile,
                         const std::string& lang,
                         const std::string& testsDir,
                         double timeLimit,
                         double memoryLimit,
                         const std::string& compilerFlags);
};