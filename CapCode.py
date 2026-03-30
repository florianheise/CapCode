import tkinter as tk
from tkinter import filedialog, messagebox
import pyperclip
import os
import sys

# --- QR code ---
import qrcode
from PIL import Image, ImageTk

# --- Calendar / Dates ---
import calendar
from datetime import date, datetime, timedelta

# ---------------- TEXT FUNCTIONS ----------------

def convert_to_caps():
    text = text_entry.get("1.0", tk.END).strip()
    pyperclip.copy(text.upper())
    result_label.config(text="Copied ALL CAPS to clipboard!")

def remove_quotes_and_copy():
    text = text_entry.get("1.0", tk.END).strip().replace('"', '')
    pyperclip.copy(text)
    result_label.config(text='Removed quotes and copied to clipboard!')

def clear_text():
    text_entry.delete("1.0", tk.END)
    result_label.config(text="Text field cleared.")
    qr_label.config(image='')
    qr_label.image = None
    result_label_qr.config(text="")

# ---------------- DATE +21 DAYS ----------------

def add_21_days_and_copy():
    input_text = text_entry.get("1.0", tk.END).strip()

    if not input_text:
        messagebox.showwarning("No date", "Please enter a date.")
        return

    parsed_date = None
    formats = ["%d/%m/%Y", "%Y-%m-%d"]

    for fmt in formats:
        try:
            parsed_date = datetime.strptime(input_text, fmt)
            break
        except ValueError:
            continue

    if parsed_date is None:
        messagebox.showerror(
            "Invalid date",
            "Enter date as:\n\nDD/MM/YYYY (e.g. 24/03/2026)\nOR\nYYYY-MM-DD"
        )
        return

    new_date = parsed_date + timedelta(days=21)
    formatted_date = new_date.strftime("%d/%m/%Y")

    pyperclip.copy(formatted_date)
    result_label.config(text=f"Date +21 days copied: {formatted_date}")

# ---------------- RESOURCE PATH ----------------

def resource_path(relative_path):
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

# ---------------- QR CODE ----------------

last_qr_image = None

def generate_qr():
    global last_qr_image
    text = text_entry.get("1.0", tk.END).strip()

    if not text:
        messagebox.showwarning("No text", "Enter text for QR code.")
        return

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=qr_box_size.get(),
        border=4
    )

    qr.add_data(text)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    last_qr_image = img

    tk_img = ImageTk.PhotoImage(img)
    qr_label.config(image=tk_img)
    qr_label.image = tk_img

    result_label_qr.config(text="QR code generated.")

def save_qr():
    if not last_qr_image:
        messagebox.showinfo("No QR", "Generate a QR code first.")
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG Image", "*.png")]
    )
    if file_path:
        last_qr_image.save(file_path)
        result_label_qr.config(text=f"Saved QR to:\n{file_path}")

def on_box_size_change(_=None):
    if text_entry.get("1.0", tk.END).strip() and qr_label.image:
        generate_qr()

# ---------------- CALENDAR ----------------

def build_current_month_calendar():
    for w in calendar_grid.winfo_children():
        w.destroy()

    today = date.today()
    cal_title.config(text=f"{calendar.month_name[today.month]} {today.year}")

    cal = calendar.Calendar()
    weeks = cal.monthdatescalendar(today.year, today.month)

    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for i, d in enumerate(days):
        tk.Label(calendar_grid, text=d, font=("TkDefaultFont", 9, "bold")).grid(row=0, column=i)

    for r, week in enumerate(weeks, start=1):
        for c, d in enumerate(week):
            bg = "#FFF2A8" if d == today else calendar_grid.cget("bg")
            fg = "black" if d.month == today.month else "#999999"

            tk.Label(
                calendar_grid, text=d.day, fg=fg, bg=bg,
                width=4, relief="ridge"
            ).grid(row=r, column=c, padx=1, pady=1)

# ---------------- UI ----------------

root = tk.Tk()
root.title("Text Processor")
root.iconbitmap(resource_path("icon.ico"))

text_entry = tk.Text(root, height=10, width=50)
text_entry.pack(pady=10)

tk.Button(root, text="Convert to ALL CAPS & Copy", command=convert_to_caps).pack(pady=4)
tk.Button(root, text='Remove " and Copy', command=remove_quotes_and_copy).pack(pady=4)
tk.Button(root, text="Add 21 Days to Date & Copy", command=add_21_days_and_copy).pack(pady=4)
tk.Button(root, text="Clear Text Field", command=clear_text).pack(pady=4)

# ---------------- QR ----------------

qr_controls = tk.Frame(root)
qr_controls.pack(pady=10)

qr_box_size = tk.IntVar(value=8)

tk.Label(qr_controls, text="QR Size:").grid(row=0, column=0)
tk.Scale(
    qr_controls, from_=4, to=40,
    orient=tk.HORIZONTAL, variable=qr_box_size,
    command=on_box_size_change
).grid(row=0, column=1)

tk.Button(qr_controls, text="Generate QR", command=generate_qr)\
    .grid(row=1, column=0, columnspan=2, pady=5)
tk.Button(qr_controls, text="Save QR", command=save_qr)\
    .grid(row=2, column=0, columnspan=2)

qr_label = tk.Label(root)
qr_label.pack(pady=8)

# ---------------- CALENDAR ----------------

calendar_frame = tk.LabelFrame(root, text="Current Month")
calendar_frame.pack(pady=10, fill="x")

cal_title = tk.Label(calendar_frame, font=("TkDefaultFont", 10, "bold"))
cal_title.pack()

calendar_grid = tk.Frame(calendar_frame)
calendar_grid.pack()

build_current_month_calendar()

# ---------------- STATUS ----------------

result_label = tk.Label(root, text="")
result_label.pack()

result_label_qr = tk.Label(root, text="", fg="green")
result_label_qr.pack()

root.mainloop()
