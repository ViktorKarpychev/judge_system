# Offline Judge System — Developer Documentation

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Language](https://img.shields.io/badge/core-C%2B%2B17-orange)
![GUI](https://img.shields.io/badge/gui-Python%203%20%2F%20Tkinter-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

> Система автоматической проверки решений олимпиадных задач по программированию.  
> Документация предназначена для разработчиков, которые поддерживают или расширяют проект.

---

## Содержание

1. [Архитектурный обзор](#1-архитектурный-обзор)
2. [Структура репозитория](#2-структура-репозитория)
3. [Ядро проверки (C++)](#3-ядро-проверки-c)
   - [Модули и их ответственность](#31-модули-и-их-ответственность)
   - [judge.h — структуры и классы](#32-judgeh--структуры-и-классы)
   - [compiler.cpp](#33-compilercpp)
   - [runner.cpp](#34-runnercpp)
   - [comparator.cpp](#35-comparatorcpp)
   - [test_runner.cpp](#36-test_runnercpp)
   - [main.cpp](#37-maincpp)
   - [WinAPI: используемые функции](#38-winapi-используемые-функции)
   - [Формат вывода JSON](#39-формат-вывода-json)
   - [Вердикты](#310-вердикты)
4. [Графический интерфейс (Python)](#4-графический-интерфейс-python)
   - [database.py](#41-databasepy)
   - [judge_proxy.py](#42-judge_proxypy)
   - [main.py](#43-mainpy)
   - [history_view.py](#44-history_viewpy)
   - [detail_view.py](#45-detail_viewpy)
   - [task_editor.py](#46-task_editorpy)
   - [Многопоточность](#47-многопоточность)
5. [Взаимодействие компонентов](#5-взаимодействие-компонентов)
6. [Сборка и запуск](#6-сборка-и-запуск)
7. [Известные проблемы](#7-известные-проблемы)
8. [Планируемые улучшения](#8-планируемые-улучшения)

---

## 1. Архитектурный обзор

Проект состоит из двух независимых компонентов, взаимодействующих через стандартный ввод/вывод:

```
┌─────────────────────────┐       args + stdin        ┌──────────────────────┐
│   GUI (Python/Tkinter)  │  ───────────────────────► │   judge.exe (C++)    │
│                         │                           │                      │
│  judge_proxy.py вызывает│       JSON в stdout       │  Компилирует, запус- │
│  subprocess.run(...)    │  ◄───────────────────────  │  кает, сравнивает    │
└─────────────────────────┘                           └──────────────────────┘
          │
          ▼
   SQLite (история посылок)
```

**Принцип разделения:** ядро (`judge.exe`) не имеет зависимостей от GUI и может быть вызвано из любой другой системы — веб-сервера, CI/CD и т.д.

---

## 2. Структура репозитория

```
judge_system/
├── core/                        # Ядро проверки на C++
│   ├── include/
│   │   ├── judge.h              # Структуры, классы, объявления
│   │   └── nlohmann/            # json.hpp (скачать отдельно)
│   ├── src/
│   │   ├── compiler.cpp         # Компиляция C++ через g++
│   │   ├── runner.cpp           # Запуск процесса с ограничениями
│   │   ├── comparator.cpp       # Сравнение вывода с эталоном
│   │   ├── test_runner.cpp      # Координация прогона тестов
│   │   └── main.cpp             # Точка входа, парсинг аргументов
│   └── judge.exe                # (появляется после сборки)
│
├── gui/                         # GUI на Python
│   ├── main.py                  # Главное окно, точка входа
│   ├── database.py              # SQLite: история посылок
│   ├── judge_proxy.py           # Вызов ядра, парсинг JSON
│   ├── history_view.py          # Окно со списком посылок
│   ├── detail_view.py           # Детальный просмотр посылки
│   ├── task_editor.py           # Редактор тестовых наборов
│   └── judge_history.db         # БД (создаётся автоматически)
│
├── examples/                    # Примеры тестов и решений
├── DEVELOPER_DOCS.md            # Руководство разработчика
├── USER_GUIDE.md                # Руководство пользователя
└── LICENSE
```

---

## 3. Ядро проверки (C++)

### 3.1. Модули и их ответственность

| Файл | Ответственность |
|---|---|
| `judge.h` | Объявления структур (`TestResult`, `JudgeResult`, ...) и классов |
| `compiler.cpp` | Компиляция C++ через `g++` |
| `runner.cpp` | Запуск дочернего процесса с лимитами CPU/RAM |
| `comparator.cpp` | Сравнение вывода (устойчивое к пробелам) |
| `test_runner.cpp` | Поиск тестов, координация запусков, сбор статистики |
| `main.cpp` | Парсинг CLI-аргументов, вывод JSON |

---

### 3.2. judge.h — структуры и классы

```cpp
#pragma once
#include <string>
#include <vector>
#include <chrono>
#include <nlohmann/json.hpp>

using json = nlohmann::json;

struct TestResult {
    std::string id;
    std::string verdict;   // "OK", "WA", "TL", "ML", "RE"
    double time   = 0.0;
    double memory = 0.0;
    std::string output;
    std::string expected;
    std::string error;
};

struct CompilationResult {
    bool success = true;
    std::string output;
};

struct JudgeResult {
    CompilationResult compilation;
    std::vector<TestResult> tests;
    struct {
        int    passed     = 0;
        int    total      = 0;
        double max_time   = 0.0;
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
        bool        ok          = true;
        std::string verdict;
        double      cpuTime     = 0.0;
        double      peakMemory  = 0.0;
        std::string stdoutData;
        std::string stderrData;
        DWORD       exitCode    = 0;
    };

    static RunResult run(const std::string& commandLine,
                         const std::string& inputData,
                         double timeLimitSec,
                         double memoryLimitMB,
                         const std::string& workDir = "");
};

class Comparator {
public:
    static bool compareOutput(const std::string& actual,
                              const std::string& expected);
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
```

---

### 3.3. compiler.cpp

Реализует `Compiler::compileCpp`:

1. Проверяет существование исходного файла.
2. Формирует командную строку: `g++ -std=c++17 -O2 <extraFlags> <source> -o <output>`.
3. Запускает через `_popen`, читает вывод.
4. Если `exitCode != 0` — компиляция считается неуспешной.
5. Возвращает `CompilationResult`.

---

### 3.4. runner.cpp

Самый сложный модуль. Алгоритм `Runner::run`:

```
1. Создать временные файлы для stdin/stdout/stderr (GetTempPathA + GetTempFileNameA)
2. Настроить STARTUPINFO с перенаправлением потоков
3. Создать Job Object, установить лимит памяти (JOBOBJECT_EXTENDED_LIMIT_INFORMATION)
4. CreateProcessA(CREATE_SUSPENDED)
5. AssignProcessToJobObject
6. ResumeThread
7. WaitForSingleObject(timeout)
8. Измерить CPU-время (GetProcessTimes: user + kernel)
9. Измерить пиковую память (GetProcessMemoryInfo → PeakWorkingSetSize)
10. Определить вердикт (TL / ML / RE / продолжить)
11. Прочитать stdout и stderr из временных файлов
12. Удалить временные файлы, закрыть хэндлы
13. Вернуть RunResult
```

> **Примечание:** Локальная вспомогательная функция создания временных файлов переименована в `CreateTempFileName`, чтобы избежать конфликта с WinAPI `GetTempFileName`.

---

### 3.5. comparator.cpp

Реализует устойчивое сравнение вывода:

- `rtrim(str)` — удаляет пробелы и табуляции в конце строки.
- `splitLines(text)` — разбивает текст на строки, применяет `rtrim`, удаляет пустые строки в конце.
- `Comparator::compareOutput(actual, expected)` — сравнивает два вектора строк; возвращает `false`, если длина или хотя бы одна строка различаются.

---

### 3.6. test_runner.cpp

Метод `TestRunner::runTests` — полный цикл проверки:

```
1. Если lang == "cpp":
     → Compiler::compileCpp(...)
     → Если CE: вернуть JudgeResult с compilation.success=false (массив tests пуст)
   Если lang == "python":
     → compilation.success = true (компиляция не нужна)

2. Сканировать testsDir на файлы *.in
   → Для каждого .in проверить наличие .out
   → Собрать список id тестов, отсортировать

3. Для каждого теста:
   → Прочитать .in и .out в строки
   → Сформировать командную строку:
       C++:    "\"<exe>\""
       Python: "python \"<source>\""
   → Runner::run(cmd, inputData, timeLimit, memLimit)
   → Если !runResult.ok → вердикт из runResult.verdict (TL/ML/RE)
   → Иначе → Comparator::compareOutput(...) → OK или WA
   → Обновить summary (passed, max_time, max_memory)

4. Для C++: удалить временный исполняемый файл
5. Вернуть JudgeResult
```

---

### 3.7. main.cpp

Точка входа:

- Ручной парсинг аргументов CLI без внешних библиотек.
- Поддерживаемые ключи:

  | Ключ | Описание |
  |---|---|
  | `--source` | Путь к исходному файлу |
  | `--lang` | Язык (`cpp` / `python`) |
  | `--tests` | Папка с тестами |
  | `--time-limit` | Лимит CPU (секунды) |
  | `--memory-limit` | Лимит RAM (МБ) |
  | `--compiler-flags` | Дополнительные флаги компилятора |

- Создаёт `TestRunner`, вызывает `runTests`, сериализует результат в JSON через nlohmann/json.
- Поле `"tests"` **всегда присутствует** в выводе (даже пустым), что защищает GUI от падения при CE.

---

### 3.8. WinAPI: используемые функции

| Функция | Цель |
|---|---|
| `CreateProcess` | Запуск процесса |
| `CreateJobObject` / `AssignProcessToJobObject` | Помещение в Job для ограничения памяти |
| `SetInformationJobObject` | Установка лимита памяти |
| `WaitForSingleObject` | Ожидание завершения с таймаутом |
| `TerminateProcess` | Принудительное завершение (TL) |
| `GetProcessTimes` | Получение процессорного времени |
| `GetProcessMemoryInfo` | Получение пикового рабочего набора |
| `GetTempPathA` / `GetTempFileNameA` / `DeleteFileA` | Управление временными файлами |

---

### 3.9. Формат вывода JSON

```json
{
    "compilation": {
        "success": true,
        "output": ""
    },
    "tests": [
        {
            "id": "001",
            "verdict": "OK",
            "time": 0.123,
            "memory": 10.5,
            "output": "5\n",
            "expected": "5\n"
        }
    ],
    "summary": {
        "passed": 1,
        "total": 1,
        "max_time": 0.123,
        "max_memory": 10.5
    }
}
```

- `compilation.output` — вывод компилятора при ошибке.
- `tests[].output` и `expected` — включаются для отладки.
- Все числовые значения в десятичном формате.

---

### 3.10. Вердикты

| Вердикт | Условие |
|---|---|
| **CE** | Только C++: компиляция завершилась с ненулевым кодом |
| **TL** | `WaitForSingleObject` вернул `WAIT_TIMEOUT` |
| **ML** | `PeakWorkingSetSize > memoryLimitMB` (даже если процесс не был убит) |
| **RE** | Процесс завершился с ненулевым кодом возврата |
| **WA** | Вывод не совпал с эталоном |
| **OK** | Всё успешно |

---

## 4. Графический интерфейс (Python)

Стек: **Tkinter** (UI), **threading** (асинхронность), **subprocess** (вызов ядра), **SQLite** (история).

---

### 4.1. database.py

Управляет таблицей `submissions` в `judge_history.db`.

**Схема таблицы:**

```sql
CREATE TABLE submissions (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp          TEXT,
    source_code        TEXT,
    language           TEXT,
    verdict            TEXT,
    time               REAL,
    memory             REAL,
    compilation_output TEXT,
    test_results       JSON
);
```

**Функции:**

| Функция | Описание |
|---|---|
| `init_db()` | Создаёт таблицу, если не существует |
| `add_submission(...)` | Добавляет запись, возвращает `id` |
| `get_all_submissions()` | Список `(id, timestamp, language, verdict, time, memory)` |
| `get_submission(id)` | Полная запись по `id` |
| `clear_all_submissions()` | Удаляет все записи и сбрасывает автоинкремент |

---

### 4.2. judge_proxy.py

Функция `run_judge(...)`:

1. Если путь к файлу не задан — создаёт временный `.cpp` или `.py`.
2. Формирует аргументы CLI для `judge.exe`.
3. Запускает через `subprocess.run` с таймаутом **60 секунд**.
4. Парсит JSON из `stdout`.
5. При ошибке возвращает словарь с ключом `"error"`.

**Обрабатываемые исключения:**

| Исключение | Причина |
|---|---|
| `FileNotFoundError` | `judge.exe` не найден |
| `subprocess.TimeoutExpired` | Ядро не ответило за 60 с |
| `json.JSONDecodeError` | Ответ не является валидным JSON |

**Путь к ядру по умолчанию:**

```python
JUDGE_EXE = os.path.join(os.path.dirname(__file__), "..", "core", "judge.exe")
```

---

### 4.3. main.py

Класс `JudgeGUI`. Основные переменные состояния:

| Переменная | Тип | Описание |
|---|---|---|
| `self.source_path` | `StringVar` | Путь к файлу с решением |
| `self.language` | `StringVar` | Язык (`cpp` / `python`) |
| `self.time_limit` | `DoubleVar` | Лимит времени (сек) |
| `self.memory_limit` | `IntVar` | Лимит памяти (МБ) |
| `self.compiler_flags` | `StringVar` | Доп. флаги компилятора |
| `self.code_text` | `Text` | Поле ручного ввода кода |

**Ключевые методы:**

- `browse_file()` — диалог выбора файла.
- `submit()` — запускает проверку в фоновом потоке.
- `_run_judge_thread()` — выполняется в потоке; вызывает `judge_proxy.run_judge`.
- `_process_result(result)` — обновляет GUI, сохраняет в БД. Использует `result.get("tests", [])` для безопасного доступа.
- `_show_error(msg)` — показывает диалог с ошибкой.

---

### 4.4. history_view.py

`open_history_window(parent)` — создаёт окно истории:

- `Treeview` с колонками: ID, timestamp, language, verdict, time, memory.
- Данные из `database.get_all_submissions()`.
- Двойной клик — открывает `detail_view`.
- Кнопка **Clear History** вызывает `clear_all_submissions()`.

---

### 4.5. detail_view.py

`open_detail_window(parent, submission)`:

- `submission` — кортеж из БД; индексы соответствуют порядку колонок.
- Поле `test_results` находится по индексу `[8]`.
- При выборе теста в таблице — отображает `output` и `expected` в текстовых полях.

---

### 4.6. task_editor.py

Класс `TaskEditor` — редактор тестовых наборов.

| Метод | Описание |
|---|---|
| `browse_folder()` | Выбор папки, загрузка тестов |
| `load_tests()` | Сканирует папку, находит пары `.in`/`.out` |
| `add_test()` | Создаёт новый тест с пустыми файлами |
| `remove_test()` | Удаляет выбранный тест |
| `update_test()` | Сохраняет содержимое полей Input/Output в файлы |
| `on_test_select()` | Загружает содержимое теста в поля при выборе |
| `save_task()` | Сохраняет конфигурацию в JSON-файл |
| `load_task()` | Загружает конфигурацию из JSON-файла |

---

### 4.7. Многопоточность

Все длительные операции выполняются в фоне, чтобы не блокировать UI. Паттерн:

```python
# Запуск фонового потока
thread = threading.Thread(target=self._run_judge_thread)
thread.daemon = True
thread.start()

# В фоновом потоке — после завершения:
self.root.after(0, self._process_result, result)
```

> **Важно:** `root.after(0, ...)` гарантирует, что обновление виджетов происходит в главном потоке Tkinter.

---

## 5. Взаимодействие компонентов

```
Пользователь
    │
    ▼ нажимает Submit
JudgeGUI.submit()
    │ запускает поток
    ▼
_run_judge_thread()
    │ вызывает
    ▼
judge_proxy.run_judge()
    │ subprocess.run(["judge.exe", "--source", ..., "--lang", ...])
    ▼
judge.exe
    │ компилирует / запускает / сравнивает
    │ выводит JSON в stdout
    ▼
judge_proxy ← парсит JSON
    │
    ▼ root.after(0, ...)
_process_result(result)
    │
    ├──► обновляет GUI
    └──► database.add_submission(...)
```

Связь компонентов — исключительно через стандартный ввод/вывод, что обеспечивает **слабую связанность**.

---

## 6. Сборка и запуск

### Требования

- **ОС:** Windows 10 / 11
- **Компилятор:** MinGW-w64 (C++17) или Visual Studio 2019+
- **Python:** 3.6+ с Tkinter
- **Библиотека:** [nlohmann/json](https://github.com/nlohmann/json) — скачать `json.hpp` и поместить в `core/include/nlohmann/`

### Сборка ядра — MinGW

```bash
cd core
g++ -std=c++17 -O2 -Iinclude src/*.cpp -o judge.exe -lpsapi
```

### Сборка ядра — Visual Studio

1. Создать консольный проект, добавить все `.cpp` из `src/`.
2. Указать `core/include` в дополнительных каталогах включения.
3. Добавить `psapi.lib` в дополнительные зависимости компоновщика.
4. Собрать в конфигурации **Release**.

### Запуск GUI

```bash
cd gui
python main.py
```

### Отладка ядра напрямую

```bash
core\judge.exe --source solution.cpp --lang cpp --tests tests/ --time-limit 2.0 --memory-limit 256
```

Вывод — JSON в `stdout`. Для Python-решения:

```bash
core\judge.exe --source solution.py --lang python --tests tests/ --time-limit 5.0 --memory-limit 256
```

---

## 7. Известные проблемы

| Проблема | Описание | Обходное решение |
|---|---|---|
| **Неточность ML** | `JOB_OBJECT_LIMIT_PROCESS_MEMORY` не гарантирует немедленного убийства процесса. Используется постфактум проверка `PeakWorkingSetSize`. | Принять как допустимое поведение; процесс получит ML даже если не был принудительно завершён. |
| **Зависимость от PATH** | Для C++ нужен `g++` в PATH, для Python — `python`. | В будущем добавить явные пути в конфиге. |
| **Временные файлы** | При аварийном завершении процесса файлы в `%TEMP%` могут не быть удалены. | Улучшить логику очистки (RAII-обёртки). |
| **Кодировка** | Windows может использовать OEM-кодировку в консоли. Ядро читает/пишет бинарно, поэтому конфликтов обычно нет, но при нестандартных локалях возможны артефакты. | Явно указывать кодировку или форсировать UTF-8 через `.manifest`. |
| **Зависший процесс** | `TerminateProcess` может не сразу убить процесс после `WaitForSingleObject(WAIT_TIMEOUT)`. | Некритично для GUI; при необходимости — добавить повторную попытку завершения. |

---

## 8. Планируемые улучшения

- [ ] Поддержка дополнительных языков: Java, C#, Pascal
- [ ] Конфигурационный файл для путей к компиляторам
- [ ] Просмотр diff при WA (подсветка расхождений построчно)
- [ ] Экспорт/импорт истории посылок в CSV
- [ ] Сохранение настроек лимитов по умолчанию
- [ ] Изоляция процесса через ограниченный токен Windows
- [ ] Улучшенный контроль памяти через `SetProcessWorkingSetSize`
- [ ] Веб-интерфейс (ядро уже готово к интеграции)

---

*Документация актуальна для текущей версии проекта. При внесении значительных изменений в архитектуру — обновляйте соответствующие разделы.*
