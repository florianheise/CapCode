import tkinter as tk
import pyperclip

import os
import sys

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




def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)





# Create the main window
root = tk.Tk()
root.iconbitmap(resource_path('icon.ico')) # Must be a .ico file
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

# Label to show result
result_label = tk.Label(root, text="")
result_label.pack()

# Run the application
root.mainloop()

# Write your code here :-)
