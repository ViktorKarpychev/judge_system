import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import json

class TaskEditor:
    def __init__(self, parent):
        self.parent = parent
        self.win = tk.Toplevel(parent)
        self.win.title("Task Editor")
        self.win.geometry("900x600")

        self.tests_dir = tk.StringVar()
        self.tests = []

        # Верхняя панель с выбором папки
        top_frame = ttk.Frame(self.win)
        top_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(top_frame, text="Tests folder:").pack(side="left")
        ttk.Entry(top_frame, textvariable=self.tests_dir, width=50).pack(side="left", padx=5)
        ttk.Button(top_frame, text="Browse", command=self.browse_folder).pack(side="left")
        ttk.Button(top_frame, text="Load", command=self.load_tests).pack(side="left", padx=5)

        # Основная область: левая и правая колонки
        main_frame = ttk.Frame(self.win)
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Левая колонка (список тестов и кнопки)
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        # Список тестов
        tree_frame = ttk.Frame(left_frame)
        tree_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(tree_frame, columns=("id",), show="headings")
        self.tree.heading("id", text="Test ID")
        self.tree.column("id", width=150)
        self.tree.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        # Кнопки управления
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill="x", pady=5)

        ttk.Button(btn_frame, text="Add Test", command=self.add_test).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Remove Selected", command=self.remove_test).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Save Task", command=self.save_task).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="Load Task", command=self.load_task).pack(side="left", padx=2)

        # Правая колонка (редактирование)
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))

        ttk.Label(right_frame, text="Input:").pack(anchor="w")
        self.input_text = tk.Text(right_frame, height=10, width=40)
        self.input_text.pack(fill="both", expand=True, pady=(0, 5))

        ttk.Label(right_frame, text="Expected Output:").pack(anchor="w")
        self.output_text = tk.Text(right_frame, height=10, width=40)
        self.output_text.pack(fill="both", expand=True, pady=(0, 5))

        ttk.Button(right_frame, text="Update Selected Test", command=self.update_test).pack(pady=5)

        self.tree.bind("<<TreeviewSelect>>", self.on_test_select)

    # ----- Методы -----
    def browse_folder(self):
        folder = filedialog.askdirectory(parent=self.win, title="Select tests folder")
        if folder:
            self.tests_dir.set(folder)
            self.load_tests()

    def load_tests(self):
        folder = self.tests_dir.get()
        if not os.path.isdir(folder):
            messagebox.showerror("Error", "Folder does not exist", parent=self.win)
            return
        self.tests.clear()
        self.tree.delete(*self.tree.get_children())
        files = os.listdir(folder)
        in_files = {f for f in files if f.endswith(".in")}
        for in_f in in_files:
            base = in_f[:-3]
            out_f = base + ".out"
            if out_f in files:
                test_id = base
                in_path = os.path.join(folder, in_f)
                out_path = os.path.join(folder, out_f)
                self.tests.append((test_id, in_path, out_path))
                self.tree.insert("", "end", values=(test_id,))

    def add_test(self):
        base_id = "test"
        counter = 1
        while any(t[0] == f"{base_id}{counter}" for t in self.tests):
            counter += 1
        test_id = f"{base_id}{counter}"
        folder = self.tests_dir.get()
        if not folder:
            messagebox.showerror("Error", "Select tests folder first", parent=self.win)
            return
        in_path = os.path.join(folder, test_id + ".in")
        out_path = os.path.join(folder, test_id + ".out")
        open(in_path, 'w').close()
        open(out_path, 'w').close()
        self.tests.append((test_id, in_path, out_path))
        self.tree.insert("", "end", values=(test_id,))

    def remove_test(self):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        test_id = item["values"][0]
        for t in self.tests:
            if t[0] == test_id:
                os.remove(t[1])
                os.remove(t[2])
                self.tests.remove(t)
                break
        self.tree.delete(selected[0])

    def update_test(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "No test selected", parent=self.win)
            return
        item = self.tree.item(selected[0])
        test_id = item["values"][0]
        for t in self.tests:
            if t[0] == test_id:
                with open(t[1], 'w') as f:
                    f.write(self.input_text.get("1.0", "end-1c"))
                with open(t[2], 'w') as f:
                    f.write(self.output_text.get("1.0", "end-1c"))
                messagebox.showinfo("Success", "Test updated", parent=self.win)
                break

    def on_test_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        item = self.tree.item(selected[0])
        test_id = item["values"][0]
        for t in self.tests:
            if t[0] == test_id:
                with open(t[1], 'r') as f:
                    self.input_text.delete("1.0", tk.END)
                    self.input_text.insert("1.0", f.read())
                with open(t[2], 'r') as f:
                    self.output_text.delete("1.0", tk.END)
                    self.output_text.insert("1.0", f.read())
                break

    def save_task(self):
        folder = self.tests_dir.get()
        if not folder:
            messagebox.showerror("Error", "No folder selected", parent=self.win)
            return
        config = {
            "tests_dir": folder,
            "tests": [{"id": t[0], "in": os.path.basename(t[1]), "out": os.path.basename(t[2])} for t in self.tests]
        }
        file_path = filedialog.asksaveasfilename(parent=self.win, defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if file_path:
            with open(file_path, 'w') as f:
                json.dump(config, f, indent=2)

    def load_task(self):
        file_path = filedialog.askopenfilename(parent=self.win, filetypes=[("JSON files", "*.json")])
        if file_path:
            with open(file_path, 'r') as f:
                config = json.load(f)
            self.tests_dir.set(config["tests_dir"])
            self.load_tests()

def open_task_editor(parent):
    TaskEditor(parent)