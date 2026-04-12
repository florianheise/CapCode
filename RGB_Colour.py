import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image
import pyperclip
import threading
import mss
from pynput import mouse

PNG_SIZES = [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]

class ColorPickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Screen Colour Picker")
        self.root.geometry("620x500")
        self.root.minsize(620, 500)

        self.rgb = (255, 255, 255)
        self.armed = False

        self.build_ui()
        self.start_mouse_listener()

    # ---------- UI ----------
    def build_ui(self):
        tk.Label(
            self.root,
            text="Screen Colour Picker",
            font=("Arial", 18, "bold")
        ).pack(pady=(16, 10))

        self.status_label = tk.Label(
            self.root,
            text="Click 'Select Colour', then click anywhere on the screen",
            fg="red",
            font=("Arial", 12),
            wraplength=560,
            justify="center"
        )
        self.status_label.pack(pady=10)

        self.color_box = tk.Canvas(
            self.root,
            width=220,
            height=220,
            bg="#ffffff",
            highlightthickness=2,
            highlightbackground="black"
        )
        self.color_box.pack(pady=12)

        self.rgb_label = tk.Label(
            self.root,
            text="RGB: (255, 255, 255)",
            font=("Arial", 13)
        )
        self.rgb_label.pack(pady=8)

        controls = tk.Frame(self.root)
        controls.pack(pady=10)

        # Select colour button
        tk.Button(
            controls,
            text="Select Colour",
            width=16,
            command=self.arm_picker
        ).grid(row=0, column=0, padx=8)

        # PNG size dropdown
        tk.Label(
            controls,
            text="PNG Size:",
            font=("Arial", 11)
        ).grid(row=0, column=1, padx=(20, 4))

        self.png_size = tk.IntVar(value=256)
        tk.OptionMenu(
            controls,
            self.png_size,
            *PNG_SIZES
        ).grid(row=0, column=2, padx=4)

        # Action buttons
        buttons = tk.Frame(self.root)
        buttons.pack(pady=14)

        tk.Button(
            buttons, text="Copy RGB",
            width=16,
            command=self.copy_rgb
        ).grid(row=0, column=0, padx=8)

        tk.Button(
            buttons, text="Save PNG",
            width=16,
            command=self.save_png
        ).grid(row=0, column=1, padx=8)

    # ---------- Picker ----------
    def arm_picker(self):
        self.armed = True
        self.status_label.config(
            text="Armed — click anywhere on the screen to pick a colour",
            fg="green"
        )

    def start_mouse_listener(self):
        def on_click(x, y, button, pressed):
            if pressed and self.armed:
                self.armed = False
                self.sample_pixel(x, y)
                self.status_label.config(
                    text="Click 'Select Colour', then click anywhere on the screen",
                    fg="red"
                )

        threading.Thread(
            target=lambda: mouse.Listener(on_click=on_click).run(),
            daemon=True
        ).start()

    # ---------- Pixel sampling (multi‑monitor safe) ----------
    def sample_pixel(self, x, y):
        with mss.mss() as sct:
            monitor = sct.monitors[0]  # virtual desktop
            img = sct.grab(monitor)

            px = x - monitor["left"]
            py = y - monitor["top"]

            r, g, b = img.pixel(px, py)[:3]
            self.rgb = (r, g, b)
            self.update_display()

    # ---------- Actions ----------
    def update_display(self):
        hex_color = "#{:02x}{:02x}{:02x}".format(*self.rgb)
        self.color_box.configure(bg=hex_color)
        self.rgb_label.config(text=f"RGB: {self.rgb}")

    def copy_rgb(self):
        pyperclip.copy(str(self.rgb))
        messagebox.showinfo("Copied", f"Copied {self.rgb} to clipboard")

    def save_png(self):
        size = self.png_size.get()
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png")]
        )
        if not path:
            return

        Image.new("RGB", (size, size), self.rgb).save(path)
        messagebox.showinfo("Saved", f"{size}×{size} PNG saved successfully")

# ---------- Run ----------
if __name__ == "__main__":
    root = tk.Tk()
    ColorPickerApp(root)
    root.mainloop()
