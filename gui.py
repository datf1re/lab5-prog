import tkinter as tk
from tkinter import messagebox, filedialog, simpledialog
import threading
import os
import subprocess

def choose_backend():
    choice = simpledialog.askstring("Выбор бэкенда", 
        "Выберите модуль сортировки:\n1 - Python\n2 - C++ (DLL)\n\nВведите 1 или 2:")
    
    if choice == "1":
        import sort_backend_py as backend
    elif choice == "2":
        import sort_backend_cpp as backend
    else:
        return None
    return backend

backend = None
while backend is None:
    backend = choose_backend()
    if backend is None:
        messagebox.showerror("Ошибка", f"Введено неверное значение")


class SortingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Внешняя сортировка CSV")
        self.root.geometry("650x700")
        
        self.input_file = tk.StringVar(value="data.csv")
        self.output_file = tk.StringVar(value="sorted.txt")
        self.selected_key = tk.StringVar(value="Средняя_цена_квартиры")
        self.sort_order = tk.StringVar(value="По возрастанию")
        self.sort_keys = ["Улица", "Номер_дома", "Год_постройки", "Аварийный", "Средняя_цена_квартиры"]
        
        self.create_widgets()
        
    def create_widgets(self):
        file_frame = tk.LabelFrame(self.root, text="Файлы", padx=10, pady=10)
        file_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(file_frame, text="Входной файл:").grid(row=0, column=0, sticky="w")
        tk.Entry(file_frame, textvariable=self.input_file, width=40).grid(row=0, column=1, padx=5)
        tk.Button(file_frame, text="Обзор", command=self.select_input).grid(row=0, column=2)
        
        tk.Label(file_frame, text="Выходной файл:").grid(row=1, column=0, sticky="w")
        tk.Entry(file_frame, textvariable=self.output_file, width=40).grid(row=1, column=1, padx=5)
        tk.Button(file_frame, text="Обзор", command=self.select_output).grid(row=1, column=2)
        
        key_frame = tk.LabelFrame(self.root, text="Параметры сортировки", padx=10, pady=10)
        key_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(key_frame, text="Ключ сортировки:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.key_dropdown = tk.OptionMenu(key_frame, self.selected_key, *self.sort_keys)
        self.key_dropdown.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        
        tk.Label(key_frame, text="Порядок:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.order_dropdown = tk.OptionMenu(key_frame, self.sort_order, "По возрастанию", "По убыванию")
        self.order_dropdown.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)
        
        self.sort_btn = tk.Button(btn_frame, text="Сортировать", command=self.start_sort,
                                   bg="green", fg="white", font=("Arial", 12), width=25)
        self.sort_btn.pack(pady=5)
        
        self.preview_btn = tk.Button(btn_frame, text="Показать результат", command=self.preview_result,
                                       bg="blue", fg="white", width=25)
        self.preview_btn.pack(pady=5)
        
        self.check_btn = tk.Button(btn_frame, text="Проверить сортировку", command=self.check_sorted,
                                    bg="orange", fg="white", width=25)
        self.check_btn.pack(pady=5)
        
        self.gen_btn = tk.Button(btn_frame, text="Сгенерировать data.csv (~1 ГБ)", command=self.generate_data,
                                    width=25)
        self.gen_btn.pack(pady=5)

        self.gen_btn = tk.Button(btn_frame, text="Очистка логов", command=self.clear_log,
                                    width=25)
        self.gen_btn.pack(pady=5)

        self.log_text = tk.Text(self.root, height=12, width=75)
        self.log_text.pack(padx=10, pady=10)
        
        scrollbar = tk.Scrollbar(self.root, command=self.log_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=scrollbar.set)
    
    def clear_log(self):
        self.log_text.delete(1.0, tk.END)

    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update()
        
    def select_input(self):
        filename = filedialog.askopenfilename(
            title="Выберите входной CSV файл",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            self.input_file.set(filename)
            
    def select_output(self):
        filename = filedialog.asksaveasfilename(
            title="Сохранить результат как",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv")]
        )
        if filename:
            self.output_file.set(filename)
    
    def generate_data(self):
        """Генерация нового файла data.csv через generator.py"""
        result = messagebox.askyesno(
            "Генерация данных",
            "Будет сгенерирован файл data.csv (~1 ГБ)\n"
            "Это займёт 5-15 минут.\n\n"
            "Продолжить?"
        )
        if not result:
            return
        
        self.log_text.delete(1.0, tk.END)
        self.log("=" * 50)
        self.log("Начало генерации data.csv (~1 ГБ)...")
        self.log("Это может занять 5-15 минут...")
        self.log("=" * 50)
        
        self.sort_btn.config(state="disabled")
        self.preview_btn.config(state="disabled")
        self.check_btn.config(state="disabled")
        self.gen_btn.config(state="disabled", text="Генерация...")
        
        thread = threading.Thread(target=self._run_generator)
        thread.start()
    
    def _run_generator(self):
        """Запуск generator.py в отдельном потоке"""
        try:
            result = subprocess.run(
                ["python", "generator.py"],
                capture_output=True,
                text=True,
                timeout=1200
            )
            
            self.root.after(0, lambda: self.log(result.stdout))
            
            if result.returncode == 0:
                self.root.after(0, lambda: self.log("\n Генерация завершена успешно!"))
                self.root.after(0, lambda: self.input_file.set("data.csv"))
                
                if os.path.exists("data.csv"):
                    size_gb = os.path.getsize("data.csv") / (1024**3)
                    self.root.after(0, lambda: self.log(f"   Размер файла: {size_gb:.2f} ГБ"))
                    self.root.after(0, lambda: self.log("   Можно начинать сортировку!"))
                else:
                    self.root.after(0, lambda: self.log("   Файл data.csv не найден!"))
            else:
                self.root.after(0, lambda: self.log(f"\n Ошибка генерации: {result.stderr}"))
                
        except subprocess.TimeoutExpired:
            self.root.after(0, lambda: self.log("\n Генерация превысила время ожидания (1 минут)"))
        except Exception as e:
            self.root.after(0, lambda: self.log(f"\n Ошибка: {e}"))
        finally:
            self.root.after(0, lambda: self.sort_btn.config(state="normal"))
            self.root.after(0, lambda: self.preview_btn.config(state="normal"))
            self.root.after(0, lambda: self.check_btn.config(state="normal"))
            self.root.after(0, lambda: self.gen_btn.config(state="normal", text="Сгенерировать data.csv (~1 ГБ)"))
            
    def start_sort(self):
        if not os.path.exists(self.input_file.get()):
            messagebox.showerror("Ошибка", "Входной файл не существует")
            return
            
        self.sort_btn.config(state="disabled", text="Сортировка...")
        self.log_text.delete(1.0, tk.END)
        self.log("=" * 50)
        self.log("Начало сортировки...")
        self.log(f"Входной файл: {self.input_file.get()}")
        self.log(f"Выходной файл: {self.output_file.get()}")
        self.log(f"Бэкенд: {backend.__name__}")
        self.log(f"Ключ сортировки: {self.selected_key.get()}")
        self.log(f"Порядок: {self.sort_order.get()}")
        self.log("=" * 50)
        
        thread = threading.Thread(target=self.run_sort)
        thread.start()
        
    def run_sort(self):
        try:
            stats = backend.sort_file(
                self.input_file.get(),
                self.output_file.get(),
                key_field=self.selected_key.get(),
                order=self.sort_order.get()
            )
            
            self.root.after(0, lambda: self.log("\n=== РЕЗУЛЬТАТ ==="))
            for k, v in stats.items():
                self.root.after(0, lambda k=k, v=v: self.log(f"{k}: {v}"))
            self.root.after(0, lambda: self.log("\n Сортировка завершена успешно!"))
            
        except Exception as e:
            self.root.after(0, lambda: self.log(f"\n ОШИБКА: {e}"))
            self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
        
        finally:
            self.root.after(0, lambda: self.sort_btn.config(state="normal", text="Сортировать"))
            
    def preview_result(self):
        output = self.output_file.get()
        if not os.path.exists(output):
            messagebox.showerror("Ошибка", "Файл результата не существует. Сначала выполните сортировку.")
            return
            
        preview_win = tk.Toplevel(self.root)
        preview_win.title("Предпросмотр результата")
        preview_win.geometry("800x600")
        
        text = tk.Text(preview_win, wrap="none")
        text.pack(fill="both", expand=True)
        
        scrollbar_y = tk.Scrollbar(text, orient="vertical", command=text.yview)
        scrollbar_x = tk.Scrollbar(text, orient="horizontal", command=text.xview)
        text.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        
        with open(output, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        total_lines = len(lines) - 1
        text.insert(tk.END, f"Всего строк: {total_lines}\n")
        text.insert(tk.END, f"Ключ сортировки: {self.selected_key.get()}\n")
        text.insert(tk.END, f"Порядок: {self.sort_order.get()}\n")
        text.insert(tk.END, "=" * 60 + "\n\n")
        
        text.insert(tk.END, "ПЕРВЫЕ 10 СТРОК (минимальные значения):\n")
        text.insert(tk.END, "-" * 50 + "\n")
        for i, line in enumerate(lines[1:11], start=1):
            text.insert(tk.END, f"{i:>6}: {line}")
        text.insert(tk.END, "\n")
        
        text.insert(tk.END, "\n" + "=" * 60 + "\n\n")
        
        text.insert(tk.END, "ПОСЛЕДНИЕ 10 СТРОК (максимальные значения):\n")
        text.insert(tk.END, "-" * 50 + "\n")
        start_idx = max(1, total_lines - 9)
        for i in range(start_idx, total_lines + 1):
            line = lines[i]
            text.insert(tk.END, f"{i:>6}: {line}")
        text.insert(tk.END, "\n")
            
    def check_sorted(self):
        output = self.output_file.get()
        if not os.path.exists(output):
            messagebox.showerror("Ошибка", "Файл результата не существует. Сначала выполните сортировку.")
            return
            
        try:
            with open(output, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            if len(lines) < 3:
                messagebox.showinfo("Результат", "Файл слишком мал для проверки")
                return
                
            key = self.selected_key.get()
            key_index = ["Улица", "Номер_дома", "Год_постройки", "Аварийный", "Средняя_цена_квартиры"].index(key)
            
            is_valid = True
            prev_value = None
            error_line = -1
            
            for i, line in enumerate(lines[1:], start=2):
                if not line.strip():
                    continue
                parts = line.strip().split(',')
                if key_index >= len(parts):
                    continue
                    
                raw_value = parts[key_index]
                
                if key_index == 0:
                    value = raw_value
                elif key_index == 1:
                    value = int(float(raw_value)) if '.' in raw_value else int(raw_value)
                elif key_index == 2:
                    value = int(float(raw_value)) if '.' in raw_value else int(raw_value)
                elif key_index == 3:
                    value = raw_value.lower() == "true"
                else:
                    value = float(raw_value)
                    
                if prev_value is not None:
                    if self.sort_order.get() == "По возрастанию":
                        if value < prev_value:
                            is_valid = False
                            error_line = i
                            break
                    else:
                        if value > prev_value:
                            is_valid = False
                            error_line = i
                            break
                prev_value = value
                    
            if is_valid:
                messagebox.showinfo("Результат", f" Файл правильно отсортирован по полю '{key}' {self.sort_order.get().lower()}!")
            else:
                messagebox.showerror("Результат", f" Ошибка: строка {error_line} нарушает порядок сортировки")
                
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось проверить файл: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SortingApp(root)
    root.mainloop()