import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
from database import init_db, add_submission
from judge_proxy import run_judge
from history_view import open_history_window
from task_editor import open_task_editor

class JudgeGUI:
    def __init__(self, root):
        self.root = root
        root.title("Offline Judge System")
        root.geometry("800x650")

        init_db()

        # Переменные
        self.source_path = tk.StringVar()
        self.tests_path = tk.StringVar()
        self.language = tk.StringVar(value="cpp")
        self.time_limit = tk.DoubleVar(value=2.0)
        self.memory_limit = tk.IntVar(value=256)
        self.compiler_flags = tk.StringVar(value="-Wall")

        # --- Фрейм выбора папки с тестами (теперь первый) ---
        frame_tests = ttk.LabelFrame(root, text="Tests Folder", padding=5)
        frame_tests.pack(fill="x", padx=10, pady=5)

        ttk.Entry(frame_tests, textvariable=self.tests_path).pack(side="left", fill="x", expand=True, padx=(0,5))
        ttk.Button(frame_tests, text="Browse Tests", command=self.browse_tests).pack(side="right")

        # --- Фрейм выбора файла решения (второй) ---
        frame_file = ttk.LabelFrame(root, text="Solution File", padding=5)
        frame_file.pack(fill="x", padx=10, pady=5)

        ttk.Entry(frame_file, textvariable=self.source_path).pack(side="left", fill="x", expand=True, padx=(0,5))
        ttk.Button(frame_file, text="Browse", command=self.browse_file).pack(side="right")

        # --- Фрейм ручного ввода кода (третий, идёт сразу за файлом) ---
        frame_code = ttk.LabelFrame(root, text="Or paste code below", padding=5)
        frame_code.pack(fill="both", expand=True, padx=10, pady=5)

        self.code_text = tk.Text(frame_code, wrap="none", height=10)
        scroll_y = ttk.Scrollbar(frame_code, orient="vertical", command=self.code_text.yview)
        scroll_x = ttk.Scrollbar(frame_code, orient="horizontal", command=self.code_text.xview)
        self.code_text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")
        self.code_text.pack(side="left", fill="both", expand=True)

        # Параметры (лимиты и флаги) остаются под кодом
        frame_params = ttk.Frame(root)
        frame_params.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_params, text="Language:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(frame_params, textvariable=self.language, values=["cpp", "python"], state="readonly", width=10).grid(row=0, column=1, padx=5)

        ttk.Label(frame_params, text="Time limit (sec):").grid(row=0, column=2, sticky="w", padx=(10,0))
        ttk.Entry(frame_params, textvariable=self.time_limit, width=8).grid(row=0, column=3)

        ttk.Label(frame_params, text="Memory limit (MB):").grid(row=0, column=4, sticky="w", padx=(10,0))
        ttk.Entry(frame_params, textvariable=self.memory_limit, width=8).grid(row=0, column=5)

        ttk.Label(frame_params, text="Compiler flags:").grid(row=1, column=0, sticky="w", pady=5)
        ttk.Entry(frame_params, textvariable=self.compiler_flags, width=40).grid(row=1, column=1, columnspan=5, sticky="w", padx=5)

        # Кнопка отправки
        self.submit_btn = ttk.Button(root, text="Submit", command=self.submit)
        self.submit_btn.pack(pady=10)

        # Прогресс
        self.progress = ttk.Progressbar(root, mode='indeterminate')
        self.progress.pack(fill="x", padx=10)

        # Кнопки для дополнительных окон
        btn_frame = ttk.Frame(root)
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="History", command=lambda: open_history_window(self.root)).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Task Editor", command=lambda: open_task_editor(self.root)).pack(side="left", padx=5)

        self.status = ttk.Label(root, text="Ready")
        self.status.pack()

    def browse_file(self):
        filename = filedialog.askopenfilename(filetypes=[("C++ files", "*.cpp"), ("Python files", "*.py"), ("All files", "*.*")])
        if filename:
            self.source_path.set(filename)

    def browse_tests(self):
        folder = filedialog.askdirectory(title="Select tests folder")
        if folder:
            self.tests_path.set(folder)

    def submit(self):
        self.submit_btn.config(state="disabled")
        self.progress.start()
        self.status.config(text="Running judge...")
        thread = threading.Thread(target=self._run_judge_thread)
        thread.daemon = True
        thread.start()

    def _run_judge_thread(self):
        source_path = self.source_path.get().strip()
        source_code = self.code_text.get("1.0", "end-1c")
        if not source_path and not source_code.strip():
            self.root.after(0, self._show_error, "No source provided")
            return

        tests_dir = self.tests_path.get().strip()
        if not tests_dir:
            self.root.after(0, self._ask_tests_folder)
            return

        lang = self.language.get()
        result = run_judge(
            source_path if source_path else None,
            source_code,
            lang,
            tests_dir,
            self.time_limit.get(),
            self.memory_limit.get(),
            self.compiler_flags.get()
        )

        self.root.after(0, self._process_result, result)

    def _ask_tests_folder(self):
        folder = filedialog.askdirectory(title="Select tests folder")
        if folder:
            self.tests_path.set(folder)
            self.submit()
        else:
            self._reset_ui()

    def _process_result(self, result):
        self.progress.stop()
        self.submit_btn.config(state="normal")
        if "error" in result:
            self.status.config(text="Error")
            messagebox.showerror("Judge Error", result["error"])
            return

        tests = result.get("tests", [])
        summary = result.get("summary", {})

        if result["compilation"]["success"]:
            if tests:
                verdicts = [t["verdict"] for t in tests]
                overall = "OK" if all(v == "OK" for v in verdicts) else next((t["verdict"] for t in tests if t["verdict"] != "OK"), "OK")
            else:
                overall = "OK"
        else:
            overall = "CE"

        add_submission(
            source_code=self.code_text.get("1.0", "end-1c") or (self.source_path.get() if self.source_path.get() else ""),
            language=self.language.get(),
            verdict=overall,
            time=summary.get("max_time", 0),
            memory=summary.get("max_memory", 0),
            compilation_output=result["compilation"]["output"],
            test_results=tests
        )

        self.status.config(text=f"Done. Verdict: {overall}")
        messagebox.showinfo("Result",
            f"Verdict: {overall}\n"
            f"Passed {summary.get('passed', 0)}/{summary.get('total', 0)} tests")

    def _show_error(self, msg):
        self.progress.stop()
        self.submit_btn.config(state="normal")
        self.status.config(text="Error")
        messagebox.showerror("Error", msg)

    def _reset_ui(self):
        self.progress.stop()
        self.submit_btn.config(state="normal")
        self.status.config(text="Ready")

if __name__ == "__main__":
    root = tk.Tk()
    app = JudgeGUI(root)
    root.mainloop()