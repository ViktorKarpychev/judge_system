#include "judge.h"
#include <windows.h>
#include <psapi.h>
#include <tlhelp32.h>
#include <string>
#include <vector>
#include <thread>
#include <chrono>
#include <iostream>

#pragma comment(lib, "advapi32.lib")
#pragma comment(lib, "user32.lib")

namespace {

    // Получение уникального имени для временного файла
    std::string CreateTempFileName(const std::string& prefix) {
        char tempPath[MAX_PATH];
        char tempFile[MAX_PATH];
        GetTempPathA(MAX_PATH, tempPath);
        GetTempFileNameA(tempPath, prefix.c_str(), 0, tempFile);
        return tempFile;
    }

    // Запись строки во временный файл
    std::string WriteStringToTempFile(const std::string& data, const std::string& prefix) {
        if (data.empty()) return "";
        std::string fileName = CreateTempFileName(prefix);
        FILE* f = fopen(fileName.c_str(), "w");
        if (f) {
            fwrite(data.c_str(), 1, data.size(), f);
            fclose(f);
            return fileName;
        }
        return "";
    }

    // Удаление файла
    void DeleteFileIfExists(const std::string& path) {
        if (!path.empty()) {
            DeleteFileA(path.c_str());
        }
    }

    // Чтение всего содержимого файла
    std::string ReadFileToString(const std::string& path) {
        std::string result;
        FILE* f = fopen(path.c_str(), "rb");
        if (f) {
            fseek(f, 0, SEEK_END);
            long size = ftell(f);
            fseek(f, 0, SEEK_SET);
            result.resize(size);
            fread(&result[0], 1, size, f);
            fclose(f);
        }
        return result;
    }
}

Runner::RunResult Runner::run(const std::string& commandLine,
                              const std::string& inputData,
                              double timeLimitSec,
                              double memoryLimitMB,
                              const std::string& workDir) {
    RunResult result;
    result.verdict = "";

    // Создаём временные файлы для stdin/stdout/stderr
    std::string stdinFile = WriteStringToTempFile(inputData, "in");
    std::string stdoutFile = CreateTempFileName("out");
    std::string stderrFile = CreateTempFileName("err");

    // Настройка STARTUPINFO для перенаправления ввода/вывода
    STARTUPINFOA si = { sizeof(si) };
    si.dwFlags = STARTF_USESTDHANDLES;
    // Создаём handles для файлов
    SECURITY_ATTRIBUTES sa = { sizeof(sa), nullptr, TRUE };
    HANDLE hStdin = CreateFileA(stdinFile.c_str(), GENERIC_READ, FILE_SHARE_READ, &sa, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    HANDLE hStdout = CreateFileA(stdoutFile.c_str(), GENERIC_WRITE, FILE_SHARE_WRITE, &sa, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    HANDLE hStderr = CreateFileA(stderrFile.c_str(), GENERIC_WRITE, FILE_SHARE_WRITE, &sa, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (hStdin == INVALID_HANDLE_VALUE || hStdout == INVALID_HANDLE_VALUE || hStderr == INVALID_HANDLE_VALUE) {
        result.ok = false;
        result.verdict = "RE";
        result.stderrData = "Failed to create temporary files";
        DeleteFileIfExists(stdinFile);
        DeleteFileIfExists(stdoutFile);
        DeleteFileIfExists(stderrFile);
        return result;
    }

    si.hStdInput = hStdin;
    si.hStdOutput = hStdout;
    si.hStdError = hStderr;

    // Создаём Job Object для контроля памяти
    HANDLE hJob = CreateJobObject(nullptr, nullptr);
    if (hJob) {
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION jobLimit = { 0 };
        jobLimit.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_PROCESS_MEMORY;
        // Лимит в байтах
        SIZE_T memoryLimitBytes = static_cast<SIZE_T>(memoryLimitMB * 1024 * 1024);
        jobLimit.ProcessMemoryLimit = memoryLimitBytes;
        SetInformationJobObject(hJob, JobObjectExtendedLimitInformation, &jobLimit, sizeof(jobLimit));
    }

    PROCESS_INFORMATION pi = { 0 };
    BOOL created = CreateProcessA(
        nullptr,                       // lpApplicationName
        const_cast<char*>(commandLine.c_str()), // lpCommandLine
        nullptr,                       // lpProcessAttributes
        nullptr,                       // lpThreadAttributes
        TRUE,                           // bInheritHandles
        CREATE_NO_WINDOW | CREATE_SUSPENDED, // dwCreationFlags (сначала suspend, чтобы добавить в job)
        nullptr,                        // lpEnvironment
        workDir.empty() ? nullptr : workDir.c_str(), // lpCurrentDirectory
        &si,                            // lpStartupInfo
        &pi                             // lpProcessInformation
    );

    // Закрываем handles файлов (процесс унаследовал копии)
    CloseHandle(hStdin);
    CloseHandle(hStdout);
    CloseHandle(hStderr);

    if (!created) {
        result.ok = false;
        result.verdict = "RE";
        result.stderrData = "CreateProcess failed: " + std::to_string(GetLastError());
        DeleteFileIfExists(stdinFile);
        DeleteFileIfExists(stdoutFile);
        DeleteFileIfExists(stderrFile);
        if (hJob) CloseHandle(hJob);
        return result;
    }

    // Помещаем процесс в Job Object
    if (hJob) {
        AssignProcessToJobObject(hJob, pi.hProcess);
    }

    // Возобновляем процесс
    ResumeThread(pi.hThread);

    // Таймер ожидания
    DWORD timeoutMs = static_cast<DWORD>(timeLimitSec * 1000) + 100; // небольшая добавка
    DWORD waitResult = WaitForSingleObject(pi.hProcess, timeoutMs);

    FILETIME createTime, exitTime, kernelTime, userTime;
    GetProcessTimes(pi.hProcess, &createTime, &exitTime, &kernelTime, &userTime);
    ULARGE_INTEGER k, u;
    k.LowPart = kernelTime.dwLowDateTime; k.HighPart = kernelTime.dwHighDateTime;
    u.LowPart = userTime.dwLowDateTime;   u.HighPart = userTime.dwHighDateTime;
    // Время в 100-нс интервалах, переводим в секунды
    result.cpuTime = (static_cast<double>(k.QuadPart + u.QuadPart) / 10.0 / 1000000.0);

    // Получаем пиковую память
    PROCESS_MEMORY_COUNTERS pmc;
    if (GetProcessMemoryInfo(pi.hProcess, &pmc, sizeof(pmc))) {
        result.peakMemory = static_cast<double>(pmc.PeakWorkingSetSize) / (1024.0 * 1024.0); // МБ
    }

    // Определяем вердикт
    if (waitResult == WAIT_TIMEOUT) {
        TerminateProcess(pi.hProcess, 1);
        result.verdict = "TL";
    } else {
        // Получаем код возврата
        DWORD exitCode = 0;
        GetExitCodeProcess(pi.hProcess, &exitCode);
        result.exitCode = exitCode;
        if (exitCode != 0) {
            result.verdict = "RE";
        }
        // Проверяем превышение памяти (даже если процесс не был убит)
        if (result.peakMemory > memoryLimitMB) {
            result.verdict = "ML";
        }
    }

    // Ждём завершения (если уже завершился, то мгновенно)
    WaitForSingleObject(pi.hProcess, INFINITE);

    // Читаем stdout и stderr
    result.stdoutData = ReadFileToString(stdoutFile);
    result.stderrData = ReadFileToString(stderrFile);

    // Очистка
    CloseHandle(pi.hProcess);
    CloseHandle(pi.hThread);
    if (hJob) CloseHandle(hJob);
    DeleteFileIfExists(stdinFile);
    DeleteFileIfExists(stdoutFile);
    DeleteFileIfExists(stderrFile);

    result.ok = true;
    if (!result.verdict.empty()) result.ok = false; // если был TL/ML/RE

    return result;
}