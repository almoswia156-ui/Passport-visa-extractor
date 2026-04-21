import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import json
import threading

from pipeline import run_document_pipeline
from learning_engine import save_feedback

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Passport & Iraqi Visa Extractor v2")
        self.root.geometry("1200x820")
        self.image_path = None
        self.last_result = None

        top_frame = tk.Frame(root)
        top_frame.pack(pady=10)

        self.load_btn = tk.Button(top_frame, text="تحميل صورة", command=self.load_image)
        self.load_btn.grid(row=0, column=0, padx=8)

        self.run_btn = tk.Button(top_frame, text="استخراج البيانات", command=self.run_extraction)
        self.run_btn.grid(row=0, column=1, padx=8)

        self.correct_btn = tk.Button(top_frame, text="حفظ تصحيح الاسم", command=self.save_correction)
        self.correct_btn.grid(row=0, column=2, padx=8)

        self.status_label = tk.Label(root, text="جاهز", fg="green")
        self.status_label.pack()

        self.image_label = tk.Label(root)
        self.image_label.pack(pady=10)

        self.fields_text = tk.Text(root, height=10)
        self.fields_text.pack(fill="both", expand=False, padx=10, pady=5)

        self.json_text = tk.Text(root, height=12)
        self.json_text.pack(fill="both", expand=True, padx=10, pady=5)

        self.corrected_text = tk.Text(root, height=8)
        self.corrected_text.pack(fill="both", expand=True, padx=10, pady=5)

    def load_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff")])
        if not file_path:
            return
        self.image_path = file_path
        img = Image.open(file_path)
        img.thumbnail((500, 300))
        img_tk = ImageTk.PhotoImage(img)
        self.image_label.configure(image=img_tk)
        self.image_label.image = img_tk
        self.status_label.config(text="تم تحميل الصورة", fg="blue")

    def run_extraction(self):
        if not self.image_path:
            messagebox.showerror("خطأ", "اختر صورة أولاً")
            return
        self.status_label.config(text="جاري المعالجة...", fg="orange")
        thread = threading.Thread(target=self.process)
        thread.start()

    def process(self):
        try:
            result = run_document_pipeline(self.image_path)
            self.last_result = result

            self.json_text.delete("1.0", tk.END)
            self.json_text.insert(tk.END, json.dumps(result, ensure_ascii=False, indent=2))

            fields = result.get("fields", {})
            pretty = "\\n".join([f"{k}: {v}" for k, v in fields.items() if k != "raw_lines"])
            self.fields_text.delete("1.0", tk.END)
            self.fields_text.insert(tk.END, pretty)

            self.corrected_text.delete("1.0", tk.END)
            self.corrected_text.insert(tk.END, result.get("corrected_text", ""))

            self.status_label.config(
                text=f"تم الاستخراج - {result['document_type']} - {result['confidence_level']} ({result['confidence_score']}%)",
                fg="green"
            )
        except Exception as e:
            self.status_label.config(text="خطأ أثناء المعالجة", fg="red")
            messagebox.showerror("Error", str(e))

    def save_correction(self):
        try:
            if not self.last_result:
                messagebox.showwarning("تحذير", "لا توجد نتيجة سابقة")
                return

            current_text = self.fields_text.get("1.0", tk.END)
            lines = current_text.splitlines()
            for line in lines:
                if "full_name" in line:
                    corrected = line.split(":", 1)[1].strip()
                    original = self.last_result["fields"].get("full_name")
                    save_feedback(original, corrected)
                    messagebox.showinfo("تم", "تم حفظ التصحيح")
                    return

            messagebox.showwarning("تحذير", "لم يتم العثور على الاسم")
        except Exception as e:
            messagebox.showerror("خطأ", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
