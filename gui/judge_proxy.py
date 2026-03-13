import subprocess
import json
import os

JUDGE_EXE = os.path.join(os.path.dirname(__file__), "..", "core", "judge.exe")

def run_judge(source_path, source_code, lang, tests_dir, time_limit, memory_limit, compiler_flags=""):
    """
    Если source_path задан, используется файл. Иначе создаётся временный файл с source_code.
    Возвращает словарь с результатами или None при ошибке.
    """
    # Создаём временный файл, если нужно
    temp_file = None
    if source_path:
        src = source_path
    else:
        import tempfile
        ext = ".cpp" if lang == "cpp" else ".py"
        with tempfile.NamedTemporaryFile(mode='w', suffix=ext, delete=False) as f:
            f.write(source_code)
            src = f.name
            temp_file = src

    cmd = [
        JUDGE_EXE,
        "--source", src,
        "--lang", lang,
        "--tests", tests_dir,
        "--time-limit", str(time_limit),
        "--memory-limit", str(memory_limit)
    ]
    if compiler_flags:
        cmd += ["--compiler-flags", compiler_flags]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            return {"error": f"Judge exited with code {proc.returncode}\n{proc.stderr}"}
        result = json.loads(proc.stdout)
        return result
    except json.JSONDecodeError:
        return {"error": "Invalid JSON from judge"}
    except subprocess.TimeoutExpired:
        return {"error": "Judge timed out"}
    except FileNotFoundError:
        return {"error": f"Judge executable not found at {JUDGE_EXE}"}
    finally:
        if temp_file and os.path.exists(temp_file):
            os.unlink(temp_file)