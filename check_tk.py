import tkinter as tk
try:
    root = tk.Tk()
    root.withdraw()
    print("Tkinter is working!")
    root.destroy()
except Exception as e:
    print(f"Tkinter Error: {e}")
