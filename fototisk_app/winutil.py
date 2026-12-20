"""Drobnosti pro Windows (tmavý titulek okna, ID aplikace pro hlavní panel)."""
import os

WIN = os.name == "nt"


def dark_titlebar(hwnd, dark):
    if not WIN or not hwnd:
        return
    try:
        import ctypes
        from ctypes import wintypes
        v = ctypes.c_int(1 if dark else 0)
        ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(wintypes.HWND(int(hwnd)), 20, ctypes.byref(v), ctypes.sizeof(v))
    except (OSError, AttributeError, ValueError):
        pass


def set_app_id():
    if not WIN:
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("krovak1.FotoTisk")
    except (OSError, AttributeError):
        pass
