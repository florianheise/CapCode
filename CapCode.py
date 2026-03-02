import tkinter as tk
from tkinter import filedialog, messagebox
import pyperclip

import os
import sys

# --- New imports for QR generation and image display ---
import qrcode
from PIL import Image, ImageTk

# --- New imports for calendar display ---
import calendar
from datetime import date

def convert_to_caps():
    input_text = text_entry.get("1.0", tk.END).strip()
    caps_text = input_text.upper()
    pyperclip.copy(caps_text)
    result_label.config(text="Copied ALL CAPS to clipboard!")

def remove_quotes_and_copy():
    input_text = text_entry.get("1.0", tk.END).strip()
    cleaned_text = input_text.replace('"', '')
    pyperclip.copy(cleaned_text)
    result_label.config(text='Removed quotes and copied to clipboard!')

def clear_text():
    text_entry.delete("1.0", tk.END)
    result_label.config(text="Text field cleared.")
    # Clear QR preview/status too
    qr_label.config(image='')
    qr_label.image = None
    result_label_qr.config(text="")

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

# --- QR code helpers ---

last_qr_image = None  # store the last generated PIL image for saving

def generate_qr():
    """Generate a QR code from the text box content and show it."""
    global last_qr_image

    data = text_entry.get("1.0", tk.END).strip()
    if not data:
        messagebox.showwarning("No text", "Please enter text (e.g., an address or URL) to encode.")
        return

    try:
        # Use the current slider value for box_size
        box = qr_box_size.get()

        qr = qrcode.QRCode(
            version=None,  # auto size
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=box,  # <-- controlled by slider
            border=4
        )
        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        last_qr_image = img

        # Display in Tkinter
        photo = ImageTk.PhotoImage(img)
        qr_label.config(image=photo)
        qr_label.image = photo  # prevent garbage collection

        result_label_qr.config(text=f"QR code generated (box_size = {box}).")
    except Exception as e:
        messagebox.showerror("QR Error", f"Failed to generate QR code:\n{e}")

def save_qr():
    """Save the last generated QR to a PNG file."""
    global last_qr_image
    if last_qr_image is None:
        messagebox.showinfo("No QR", "Generate a QR code first.")
        return

    file_path = filedialog.asksaveasfilename(
        title="Save QR Code",
        defaultextension=".png",
        filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")]
    )
    if file_path:
        try:
            last_qr_image.save(file_path, format="PNG")
            result_label_qr.config(text=f"Saved QR to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not save the QR code:\n{e}")

# Optional: live preview update when moving the slider (only if text present)
def on_box_size_change(_evt=None):
    data_present = text_entry.get("1.0", tk.END).strip() != ""
    if data_present and qr_label.image is not None:
        # Re-generate to reflect new size
        generate_qr()

# --- Calendar helpers ---

def build_current_month_calendar():
    """
    Build a month grid for the current month with the current day highlighted.
    Renders into calendar_grid inside calendar_frame.
    """
    # Clear old grid (if any)
    for child in calendar_grid.winfo_children():
        child.destroy()

    today = date.today()
    year, month = today.year, today.month

    # Title: "Month YYYY"
    cal_title.config(text=f"{calendar.month_name[month]} {year}")

    # Prepare calendar weeks (Monday first)
    cal = calendar.Calendar(firstweekday=0)  # 0=Monday, 6=Sunday
    weeks = cal.monthdatescalendar(year, month)

    # Day-of-week headers
    headers = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for col, h in enumerate(headers):
        lbl = tk.Label(calendar_grid, text=h, font=("TkDefaultFont", 9, "bold"))
        lbl.grid(row=0, column=col, padx=2, pady=2, sticky="nsew")

    # Default background (for non-highlight)
    default_bg = calendar_grid.cget("bg")

    # Dates grid
    for r, week in enumerate(weeks, start=1):
        for c, d in enumerate(week):
            is_current_month = (d.month == month)
            is_today = (d == today)
            fg = "black" if is_current_month else "#9A9A9A"
            bg = "#FFF2A8" if is_today else default_bg  # soft highlight for today
            cell = tk.Label(
                calendar_grid,
                text=str(d.day),
                fg=fg,
                bg=bg,
                width=4,
                relief="ridge",
                borderwidth=1
            )
            cell.grid(row=r, column=c, padx=1, pady=1, sticky="nsew")

    # Make columns expand evenly
    for i in range(7):
        calendar_grid.grid_columnconfigure(i, weight=1)

# --- UI setup ---

# Create the main window
root = tk.Tk()
root.iconbitmap(resource_path('icon.ico'))  # Must be a .ico file
root.title("Text Processor")

# Create a text entry widget
text_entry = tk.Text(root, height=10, width=50)
text_entry.pack(pady=10)

# Create buttons
convert_button = tk.Button(root, text="Convert to ALL CAPS & Copy", command=convert_to_caps)
convert_button.pack(pady=5)

remove_quotes_button = tk.Button(root, text='Remove " and Copy', command=remove_quotes_and_copy)
remove_quotes_button.pack(pady=5)

clear_button = tk.Button(root, text="Clear Text Field", command=clear_text)
clear_button.pack(pady=5)

# --- QR controls ---
qr_controls = tk.Frame(root)
qr_controls.pack(pady=10)

# Slider to control QR box_size (module pixel size)
qr_box_size = tk.IntVar(value=8)  # default size
size_label = tk.Label(qr_controls, text="QR Size (box_size):")
size_label.grid(row=0, column=0, padx=(0, 6), sticky="e")

size_slider = tk.Scale(
    qr_controls,
    from_=4, to=40,  # practical range
    orient=tk.HORIZONTAL,
    variable=qr_box_size,
    command=on_box_size_change  # live preview (optional)
)
size_slider.grid(row=0, column=1, padx=6, sticky="we")

qr_controls.grid_columnconfigure(1, weight=1)

generate_qr_button = tk.Button(qr_controls, text="Generate QR from Text Box", command=generate_qr)
generate_qr_button.grid(row=1, column=0, padx=5, pady=5, sticky="we", columnspan=2)

save_qr_button = tk.Button(qr_controls, text="Save QR as PNG", command=save_qr)
save_qr_button.grid(row=2, column=0, padx=5, pady=5, sticky="we", columnspan=2)

# QR preview area
qr_label = tk.Label(root)  # will display the QR image
qr_label.pack(pady=8)

# --- Calendar section (NEW) ---
calendar_frame = tk.LabelFrame(root, text="Current Month")
calendar_frame.pack(pady=10, fill="x")

cal_title = tk.Label(calendar_frame, text="", font=("TkDefaultFont", 10, "bold"))
cal_title.pack(pady=(6, 2))

calendar_grid = tk.Frame(calendar_frame)
calendar_grid.pack(pady=(0, 6), fill="x")

# Build the calendar now
build_current_month_calendar()

# Status labels
result_label = tk.Label(root, text="")
result_label.pack()

result_label_qr = tk.Label(root, text="", fg="green")
result_label_qr.pack()

# Run the application
root.mainloop()
