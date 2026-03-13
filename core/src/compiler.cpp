#include "judge.h"
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <array>
#include <filesystem>
#include <windows.h>

namespace fs = std::filesystem;

CompilationResult Compiler::compileCpp(const std::string& sourceFile,
                                        const std::string& extraFlags,
                                        const std::string& outputExe) {
    CompilationResult result;

    // Проверяем существование исходника
    if (!fs::exists(sourceFile)) {
        result.success = false;
        result.output = "Source file not found: " + sourceFile;
        return result;
    }

    // Формируем команду компиляции
    std::string cmd = "g++ -std=c++17 -O2 " + extraFlags + " \"" + sourceFile + "\" -o \"" + outputExe + "\" 2>&1";

    // Запускаем компилятор и читаем вывод
    std::array<char, 4096> buffer;
    std::string compilerOutput;
    FILE* pipe = _popen(cmd.c_str(), "r");
    if (!pipe) {
        result.success = false;
        result.output = "Failed to run compiler";
        return result;
    }
    while (fgets(buffer.data(), buffer.size(), pipe) != nullptr) {
        compilerOutput += buffer.data();
    }
    int exitCode = _pclose(pipe);

    if (exitCode != 0) {
        result.success = false;
        result.output = compilerOutput;
    } else {
        result.success = true;
        result.output = compilerOutput.empty() ? "" : compilerOutput;
    }
    return result;
}