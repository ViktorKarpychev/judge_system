import tkinter as tk
from tkinter import ttk, scrolledtext
import json

def open_detail_window(parent, submission):
    win = tk.Toplevel(parent)
    win.title(f"Submission {submission[0]} Details")
    win.geometry("1000x700")

    # Верхняя панель с общей информацией
    info_frame = ttk.LabelFrame(win, text="Submission Info", padding=5)
    info_frame.pack(fill="x", padx=10, pady=5)

    info_grid = ttk.Frame(info_frame)
    info_grid.pack(fill="x")

    ttk.Label(info_grid, text=f"ID: {submission[0]}").grid(row=0, column=0, sticky="w", padx=5)
    ttk.Label(info_grid, text=f"Time: {submission[5]:.3f} s").grid(row=0, column=1, sticky="w", padx=20)
    ttk.Label(info_grid, text=f"Memory: {submission[6]:.2f} MB").grid(row=0, column=2, sticky="w", padx=20)
    ttk.Label(info_grid, text=f"Language: {submission[3]}").grid(row=1, column=0, sticky="w", padx=5)
    ttk.Label(info_grid, text=f"Verdict: {submission[4]}").grid(row=1, column=1, sticky="w", padx=20)

    # Основная область с двумя колонками
    main_frame = ttk.Frame(win)
    main_frame.pack(fill="both", expand=True, padx=10, pady=5)

    # Левая колонка (вывод компиляции + таблица тестов)
    left_frame = ttk.Frame(main_frame)
    left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

    # Вывод компиляции
    comp_frame = ttk.LabelFrame(left_frame, text="Compilation Output", padding=5)
    comp_frame.pack(fill="x", pady=(0, 5))

    comp_text = scrolledtext.ScrolledText(comp_frame, height=6)
    comp_text.pack(fill="both", expand=True)
    comp_text.insert("1.0", submission[7] or "(no output)")
    comp_text.config(state="disabled")  # делаем нередактируемым

    # Таблица тестов
    tests_frame = ttk.LabelFrame(left_frame, text="Test Results", padding=5)
    tests_frame.pack(fill="both", expand=True)

    tree = ttk.Treeview(tests_frame, columns=("id", "verdict", "time", "memory"), show="headings")
    tree.heading("id", text="Test")
    tree.heading("verdict", text="Verdict")
    tree.heading("time", text="Time (s)")
    tree.heading("memory", text="Memory (MB)")
    tree.column("id", width=80)
    tree.column("verdict", width=100)
    tree.column("time", width=100)
    tree.column("memory", width=100)

    scroll_tests = ttk.Scrollbar(tests_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll_tests.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll_tests.pack(side="right", fill="y")

    # Загрузка тестов из JSON
    test_results = json.loads(submission[8])
    for tr in test_results:
        tree.insert("", "end", values=(tr["id"], tr["verdict"], f"{tr['time']:.3f}", f"{tr['memory']:.2f}"))

    # Правая колонка (детали вывода)
    right_frame = ttk.Frame(main_frame)
    right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))

    ttk.Label(right_frame, text="Program output:").pack(anchor="w")
    out_text = scrolledtext.ScrolledText(right_frame, height=15)
    out_text.pack(fill="both", expand=True, pady=(0, 10))
    out_text.config(state="disabled")  # делаем нередактируемым

    ttk.Label(right_frame, text="Expected output:").pack(anchor="w")
    exp_text = scrolledtext.ScrolledText(right_frame, height=15)
    exp_text.pack(fill="both", expand=True)
    exp_text.config(state="disabled")  # делаем нередактируемым

    # Функция обновления текста в нередактируемых полях
    def set_text(widget, content):
        widget.config(state="normal")
        widget.delete("1.0", tk.END)
        widget.insert("1.0", content)
        widget.config(state="disabled")

    # Обработчик выбора теста
    def on_test_select(event):
        sel = tree.selection()
        if not sel:
            return
        item = tree.item(sel[0])
        test_id = item["values"][0]
        for tr in test_results:
            if tr["id"] == test_id:
                set_text(out_text, tr.get("output", ""))
                set_text(exp_text, tr.get("expected", ""))
                break

    tree.bind("<<TreeviewSelect>>", on_test_select)