import tkinter as tk
from tkinter import ttk, messagebox
from database import get_all_submissions, get_submission, clear_all_submissions
from detail_view import open_detail_window

def open_history_window(parent):
    win = tk.Toplevel(parent)
    win.title("Submission History")
    win.geometry("800x400")

    # Функция загрузки данных в tree
    def load_data():
        # Очищаем старые записи
        for row in tree.get_children():
            tree.delete(row)
        rows = get_all_submissions()
        for row in rows:
            tree.insert("", "end", values=row)

    tree = ttk.Treeview(win, columns=("id", "timestamp", "lang", "verdict", "time", "memory"), show="headings")
    tree.heading("id", text="ID")
    tree.heading("timestamp", text="Timestamp")
    tree.heading("lang", text="Language")
    tree.heading("verdict", text="Verdict")
    tree.heading("time", text="Time (s)")
    tree.heading("memory", text="Memory (MB)")

    tree.column("id", width=50)
    tree.column("timestamp", width=150)
    tree.column("lang", width=80)
    tree.column("verdict", width=80)
    tree.column("time", width=80)
    tree.column("memory", width=100)

    scroll = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)

    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    # Кнопка очистки истории
    btn_frame = ttk.Frame(win)
    btn_frame.pack(fill="x", pady=5)

    def clear_history():
        if messagebox.askyesno("Confirm", "Delete all submission history?"):
            clear_all_submissions()
            load_data()

    clear_btn = ttk.Button(btn_frame, text="Clear History", command=clear_history)
    clear_btn.pack(side="right", padx=10)

    # Загружаем данные
    load_data()

    def on_double_click(event):
        item = tree.selection()[0]
        sub_id = tree.item(item, "values")[0]
        detail = get_submission(sub_id)
        if detail:
            open_detail_window(win, detail)

    tree.bind("<Double-1>", on_double_click)