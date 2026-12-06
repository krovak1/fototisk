# Spouštěč pro Windows instalátor (bez PyInstalleru): při prvním spuštění doinstaluje PyQt6.
import os, sys, subprocess
try:
    import PyQt6.QtPrintSupport  # noqa
except ImportError:
    try:
        import tkinter as tk
        from tkinter import messagebox
        r = tk.Tk(); r.withdraw()
        messagebox.showinfo("FotoTisk", "Při prvním spuštění se doinstaluje knihovna PyQt6.\nChvíli strpení…")
        r.destroy()
    except Exception:
        pass
    py = sys.executable.replace("pythonw.exe", "python.exe")
    subprocess.call([py, "-m", "pip", "install", "--user", "PyQt6"], creationflags=0x08000000)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fototisk
fototisk.main()
