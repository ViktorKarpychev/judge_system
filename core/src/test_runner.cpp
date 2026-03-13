#include "judge.h"
#include <windows.h>      // для функций WinAPI (GetTempPathA и др.)
#include <filesystem>
#include <regex>
#include <fstream>
#include <iostream>
#include <algorithm>

namespace fs = std::filesystem;

JudgeResult TestRunner::runTests(const std::string& sourceFile,
                                  const std::string& lang,
                                  const std::string& testsDir,
                                  double timeLimit,
                                  double memoryLimit,
                                  const std::string& compilerFlags) {
    JudgeResult result;

    // Компиляция для C++
    std::string executable;
    if (lang == "cpp") {
        // Генерируем уникальное имя для exe
        char tempPath[MAX_PATH];
        char tempFile[MAX_PATH];
        GetTempPathA(MAX_PATH, tempPath);
        GetTempFileNameA(tempPath, "judge", 0, tempFile);
        executable = tempFile;
        executable += ".exe"; // GetTempFileName создаёт файл, но без .exe, переименуем
        DeleteFileA(tempFile); // удаляем временный файл
        // Компилируем
        auto compResult = Compiler::compileCpp(sourceFile, compilerFlags, executable);
        result.compilation = compResult;
        if (!compResult.success) {
            // Ошибка компиляции – тесты не запускаем
            result.summary.total = 0;
            return result;
        }
    } else if (lang == "python") {
        // Для python компиляция не нужна
        result.compilation.success = true;
        result.compilation.output = "";
    } else {
        // Неподдерживаемый язык
        result.compilation.success = false;
        result.compilation.output = "Unsupported language: " + lang;
        return result;
    }

    // Сканируем тесты
    std::vector<std::string> testIds;
    std::regex inPattern(R"(^(.*)\.in$)", std::regex::icase);
    for (const auto& entry : fs::directory_iterator(testsDir)) {
        if (entry.is_regular_file()) {
            std::string filename = entry.path().filename().string();
            std::smatch match;
            if (std::regex_match(filename, match, inPattern)) {
                testIds.push_back(match[1].str());
            }
        }
    }
    std::sort(testIds.begin(), testIds.end()); // стабильный порядок

    result.summary.total = testIds.size();

    // Запускаем каждый тест
    for (const auto& id : testIds) {
        TestResult tr;
        tr.id = id;

        // Читаем входные данные
        std::string inPath = (fs::path(testsDir) / (id + ".in")).string();
        std::ifstream inFile(inPath);
        std::string inputData((std::istreambuf_iterator<char>(inFile)), std::istreambuf_iterator<char>());

        // Читаем ожидаемый вывод
        std::string outPath = (fs::path(testsDir) / (id + ".out")).string();
        std::ifstream outFile(outPath);
        std::string expectedData((std::istreambuf_iterator<char>(outFile)), std::istreambuf_iterator<char>());
        tr.expected = expectedData; // сохраняем для возможного отображения

        // Формируем командную строку для запуска
        std::string cmdLine;
        if (lang == "cpp") {
            cmdLine = "\"" + executable + "\"";
        } else { // python
            cmdLine = "python \"" + sourceFile + "\"";
        }

        auto runResult = Runner::run(cmdLine, inputData, timeLimit, memoryLimit);

        tr.time = runResult.cpuTime;
        tr.memory = runResult.peakMemory;
        tr.output = runResult.stdoutData;
        tr.error = runResult.stderrData;

        // Определяем вердикт
        if (!runResult.ok) {
            tr.verdict = runResult.verdict.empty() ? "RE" : runResult.verdict;
        } else {
            if (Comparator::compareOutput(runResult.stdoutData, expectedData)) {
                tr.verdict = "OK";
                result.summary.passed++;
            } else {
                tr.verdict = "WA";
            }
        }

        // Обновляем summary
        if (tr.time > result.summary.max_time) result.summary.max_time = tr.time;
        if (tr.memory > result.summary.max_memory) result.summary.max_memory = tr.memory;

        result.tests.push_back(tr);
    }

    // Удаляем временный exe для C++
    if (lang == "cpp" && !executable.empty()) {
        DeleteFileA(executable.c_str());
    }

    return result;
}