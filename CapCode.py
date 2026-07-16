#
# pip install yt-dlp
# pip install pyperclip
# pip install qrcode[pil]
# pip install pyspellchecker
#

import yt_dlp
import re
import tkinter as tk
from tkinter import filedialog, messagebox
import pyperclip
import os
import sys
import calendar
from datetime import date, datetime, timedelta

import qrcode
from PIL import Image, ImageTk
from spellchecker import SpellChecker

spell = SpellChecker()

# ---------------- RENAME DWG FILES TO MATCH PDF FILES --------

# ---------------- RENAME DWG FILES TO MATCH PDF FILES ----------------

def rename_dwgs_from_file_list():

    text = text_entry.get("1.0", tk.END).strip()

    if not text:
        messagebox.showerror("Error", "Paste a file list first.")
        return

    directory = filedialog.askdirectory(
        title="Select Folder Containing DWG/PDF Files"
    )

    if not directory:
        return

    files = [line.strip() for line in text.splitlines() if line.strip()]

    pdf_lookup = {}

    # ------------------------------------------------------------
    # Build PDF lookup
    # ------------------------------------------------------------
    pdf_lookup = {}

    for file in files:

        if not file.lower().endswith(".pdf"):
            continue

        pdf_stem = os.path.splitext(file)[0].upper()

        # Finds:
        # A00.01
        # A01.05
        # B02.00
        # DA01.10

        match = re.search(
            r'([A-Z]+\d+\.\d+)',
            pdf_stem
        )

        if match:
            drawing_no = match.group(1)
            pdf_lookup[drawing_no] = file

    renamed = []

    # ------------------------------------------------------------
    # Rename DWGs
    # ------------------------------------------------------------
    for file in files:

        if not file.lower().endswith(".dwg"):
            continue

      
        dwg_stem = os.path.splitext(file)[0].upper()

        match = re.search( r'([A-Z]+\d+)-(\d+)',dwg_stem)

        if not match:
            continue

        dwg_code = f"{match.group(1)}.{match.group(2)}"

        if dwg_code not in pdf_lookup:
            continue

        pdf_name = pdf_lookup[dwg_code]

        new_dwg_name = os.path.splitext(pdf_name)[0] + ".dwg"

        old_path = os.path.join(directory, file)
        new_path = os.path.join(directory, new_dwg_name)

        try:

            if os.path.exists(new_path):
                renamed.append(
                    f"SKIPPED: {new_dwg_name} already exists"
                )
                continue

            os.rename(old_path, new_path)

            renamed.append(
                f"{file} -> {new_dwg_name}"
            )

        except Exception as e:
            renamed.append(
                f"ERROR: {file} -> {str(e)}"
            )

    if renamed:

        output = "\n".join(renamed)

        text_entry.delete("1.0", tk.END)
        text_entry.insert("1.0", output)

        safe_copy(output)

        result_label.config(
            text=f"Processed {len(renamed)} DWG file(s)."
        )

    else:
        result_label.config(
            text="No matching DWG/PDF pairs found."
        )

# ---------------- UTILITY ----------------

def safe_copy(text):
    try:
        pyperclip.copy(text)
    except pyperclip.PyperclipException:
        messagebox.showerror("Clipboard Error", "Clipboard not available.")

def resource_path(relative_path):
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

# ---------------- TEXT TOOLS ----------------

def convert_to_caps():
    text = text_entry.get("1.0", tk.END).strip()
    safe_copy(text.upper())
    result_label.config(text="Copied ALL CAPS to clipboard!")

def remove_quotes_and_copy():
    text = text_entry.get("1.0", tk.END).strip().replace('"', "")
    safe_copy(text)
    result_label.config(text="Removed quotes and copied to clipboard!")

def clear_text():
    text_entry.delete("1.0", tk.END)
    qr_label.config(image="")
    qr_label.image = None
    result_label.config(text="Cleared text.")
    qr_status.config(text="")

# ---------------- DRAWING FILE LIST TO TABLE ----------------

def drawing_file_list_to_table():
    text = text_entry.get("1.0", tk.END).strip()

    if not text:
        messagebox.showerror("Error", "Paste drawing file names first.")
        return

    rows = []

    # Accepts:
    # A123_Site Plan (3).pdf
    # DA123_Floor Plan (2).pdf
    # A01.12_SITE PLAN - PROPOSED (3).pdf
    # SK01_CONCEPT SKETCH (1).pdf

    pattern = re.compile(
        r'^([^_]+)_([^(]+?)\s*\((\d+)\)\.pdf$',
        re.IGNORECASE
    )

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        match = pattern.match(line)

        if match:
            drawing_number = match.group(1).strip()
            drawing_title = match.group(2).replace("_", " ").strip()
            revision = match.group(3).strip()

            rows.append([
                drawing_number,
                drawing_title,
                revision
            ])

    if len(rows) == 0:
        messagebox.showerror(
            "No Matches",
            "No valid drawing filenames found."
        )
        return

    output_rows = [] + rows

    table_text = "\n".join(
        "\t".join(row)
        for row in output_rows
    )

    # Put the table back into the textbox
    text_entry.delete("1.0", tk.END)
    text_entry.insert("1.0", table_text)

    # Copy to clipboard
    safe_copy(table_text)

    result_label.config(
        text=f"Converted {len(rows)} drawing file(s) to table and copied."
    )


# ---------------- SPELL CHECK ----------------

def spell_check_text():
    text = text_entry.get("1.0", tk.END).strip()
    if not text:
        messagebox.showinfo("Spell Check", "No text to check.")
        return

    words = text.split()
    misspelled = spell.unknown(words)

    corrected = []
    changes = {}

    for w in words:
        if w.isupper():
            corrected.append(w)
            continue
        if w in misspelled:
            c = spell.correction(w)
            if c != w:
                changes[w] = c
            corrected.append(c)
        else:
            corrected.append(w)

    if not changes:
        messagebox.showinfo("Spell Check", "No spelling errors found ✅")
        return

    preview = "\n".join(f"{k} → {v}" for k, v in changes.items())
    if messagebox.askyesno("Corrections", f"{preview}\n\nApply corrections?"):
        new_text = " ".join(corrected)
        text_entry.delete("1.0", tk.END)
        text_entry.insert(tk.END, new_text)
        safe_copy(new_text)
        result_label.config(text="Spell-checked text applied & copied.")

# ---------------- DIRECTORY FILE LIST ----------------

def copy_file_list_from_directory():
    path = text_entry.get("1.0", tk.END).strip().strip('"')
    if not os.path.isdir(path):
        messagebox.showerror("Invalid Path", "Please enter a valid directory.")
        return

    files = sorted(f for f in os.listdir(path) if os.path.isfile(os.path.join(path, f)))
    if not files:
        messagebox.showinfo("Empty", "No files found.")
        return

    result = "\n".join(files)
    text_entry.delete("1.0", tk.END)
    text_entry.insert(tk.END, result)
    safe_copy(result)
    result_label.config(text=f"Copied {len(files)} file(s).")

# ---------------- DATE +21 ----------------

def add_21_days_and_copy():
    raw = text_entry.get("1.0", tk.END).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            d = datetime.strptime(raw, fmt)
            new = (d + timedelta(days=21)).strftime("%d/%m/%Y")
            safe_copy(new)
            result_label.config(text=f"Date +21 days copied: {new}")
            return
        except ValueError:
            pass
    messagebox.showerror("Invalid Date", "Use DD/MM/YYYY or YYYY-MM-DD")

# ---------------- QR CODE ----------------

last_qr_image = None

def generate_qr():
    global last_qr_image
    text = text_entry.get("1.0", tk.END).strip()
    if not text:
        messagebox.showwarning("QR", "No text entered.")
        return

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=qr_size.get(),
        border=4
    )
    qr.add_data(text)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    last_qr_image = img

    tk_img = ImageTk.PhotoImage(img)
    qr_label.config(image=tk_img)
    qr_label.image = tk_img
    qr_status.config(text="QR generated.")

def save_qr():
    if not last_qr_image:
        messagebox.showinfo("QR", "Generate QR first.")
        return

    file = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG", "*.png")]
    )
    if file:
        last_qr_image.save(file)
        qr_status.config(text=f"QR saved:\n{file}")

def on_qr_resize(_=None):
    if text_entry.get("1.0", tk.END).strip():
        generate_qr()

# ---------------- CALENDAR ----------------

def build_current_month_calendar():
    for w in calendar_grid.winfo_children():
        w.destroy()

    today = date.today()
    cal_title.config(text=f"{calendar.month_name[today.month]} {today.year}")

    cal = calendar.Calendar(calendar.MONDAY)
    weeks = cal.monthdatescalendar(today.year, today.month)

    headers = ["Wk", "", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for i, h in enumerate(headers):
        tk.Label(calendar_grid, text=h, font=("TkDefaultFont", 9, "bold"),
                 width=4 if h else 2).grid(row=0, column=i)

    for r, week in enumerate(weeks, start=1):
        wk = week[0].isocalendar()[1]
        tk.Label(calendar_grid, text=wk, relief="ridge", width=4)\
            .grid(row=r, column=0, padx=1, pady=1)

        tk.Label(calendar_grid, text="", width=2)\
            .grid(row=r, column=1)

        for c, d in enumerate(week, start=2):
            bg = "#FFF2A8" if d == today else calendar_grid.cget("bg")
            fg = "black" if d.month == today.month else "#999999"
            tk.Label(calendar_grid, text=d.day, width=4, fg=fg, bg=bg,
                     relief="ridge")\
                .grid(row=r, column=c, padx=1, pady=1)


# ---------------- YOUTUBE DOWNLOAD ----------------

def download_youtube_video():
    url = text_entry.get("1.0", tk.END).strip()
    if not url:
        messagebox.showerror("Error", "Please enter a YouTube URL.")
        return

    save_path = filedialog.askdirectory(title="Select Download Folder")
    if not save_path:
        return

    try:
        ydl_opts = {
            'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        result_label.config(text="✅ YouTube video downloaded successfully!")

    except Exception as e:
        messagebox.showerror("Download Error", str(e))

# ---------------- UI ----------------

root = tk.Tk()
root.title("Text Processor")
root.attributes("-topmost", True)
root.after(100, lambda: root.attributes("-topmost", True))


try:
    root.iconbitmap(resource_path("icon.ico"))
except Exception:
    pass

text_entry = tk.Text(root, height=10, width=52)
text_entry.pack(pady=8)

tk.Button(root, text="Convert to ALL CAPS & Copy", command=convert_to_caps).pack(pady=2)
tk.Button(root, text='Remove " and Copy', command=remove_quotes_and_copy).pack(pady=2)
tk.Button(root, text="Spell Check Text", command=spell_check_text).pack(pady=2)
tk.Button(root, text="Add 21 Days to Date & Copy", command=add_21_days_and_copy).pack(pady=2)
tk.Button(root, text="Copy File List from Directory", command=copy_file_list_from_directory).pack(pady=2)
tk.Button(root, text="Convert Drawing Files to Excel Table", command=drawing_file_list_to_table).pack(pady=2)
tk.Button(root, text="Rename DWGs To Match PDFs", command=rename_dwgs_from_file_list).pack(pady=2)
tk.Button(root, text="Clear Text", command=clear_text).pack(pady=2)
tk.Button(root, text="Download YouTube Video", command=download_youtube_video).pack(pady=4)
# ---- QR ----
qr_frame = tk.Frame(root)
qr_frame.pack(pady=8)

qr_size = tk.IntVar(value=8)
tk.Label(qr_frame, text="QR Size").grid(row=0, column=0)
tk.Scale(qr_frame, from_=4, to=40, orient=tk.HORIZONTAL,
         variable=qr_size, command=on_qr_resize).grid(row=0, column=1)

tk.Button(qr_frame, text="Generate QR", command=generate_qr)\
    .grid(row=1, column=0, columnspan=2, pady=4)
tk.Button(qr_frame, text="Save QR", command=save_qr)\
    .grid(row=2, column=0, columnspan=2)

qr_label = tk.Label(root)
qr_label.pack(pady=6)

qr_status = tk.Label(root, text="", fg="green")
qr_status.pack()

# ---- Calendar ----
calendar_frame = tk.LabelFrame(root, text="Current Month")
calendar_frame.pack(pady=10)

cal_title = tk.Label(calendar_frame, font=("TkDefaultFont", 10, "bold"))
cal_title.pack()

calendar_grid = tk.Frame(calendar_frame)
calendar_grid.pack()

build_current_month_calendar()

# ---- Status ----
result_label = tk.Label(root, text="")
result_label.pack(pady=4)

root.mainloop()
