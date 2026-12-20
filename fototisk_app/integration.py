"""Položka „Vytisknout fotky“ v kontextovém menu – Windows (registr HKCU) a Linux (Dolphin, Nautilus, Nemo)."""
import os
import shutil
import stat
import sys

WIN = os.name == "nt"
VERB = "Vytisknout fotky (FotoTisk)"
SYSTEM_FILES = ("/usr/share/kio/servicemenus/fototisk.desktop", "/usr/share/kservices5/ServiceMenus/fototisk.desktop")
MIMES = "image/jpeg;image/png;image/webp;image/tiff;image/bmp;image/gif;image/heic;image/avif;inode/directory;"


def _cmd():
    """Příkaz, kterým se FotoTisk spouští (zamrzlé exe, nainstalovaný launcher, nebo skript)."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    if not WIN and shutil.which("fototisk"):
        return [shutil.which("fototisk")]
    py = sys.executable
    if WIN and py.lower().endswith("python.exe"):
        cand = py[:-10] + "pythonw.exe"
        if os.path.exists(cand):
            py = cand
    script = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fototisk.py"))
    return [py, script]


def _quote(parts):
    return " ".join('"%s"' % p if " " in p else p for p in parts)


# ------------------------------------------------------------------ Windows
_WIN_KEYS = (r"Software\Classes\SystemFileAssociations\image\shell\FotoTisk", r"Software\Classes\Directory\shell\FotoTisk")


def _win_enabled():
    import winreg
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            winreg.CloseKey(winreg.OpenKey(root, _WIN_KEYS[0]))
            return True
        except OSError:
            pass
    return False


def _win_system():
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _WIN_KEYS[0]))
        return True
    except OSError:
        return False


def _win_set(on):
    import winreg
    exe = _cmd()
    for k in _WIN_KEYS:
        if on:
            key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, k)
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, VERB)
            winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, exe[0] + ",0" if len(exe) == 1 else "imageres.dll,51")
            winreg.SetValueEx(key, "MultiSelectModel", 0, winreg.REG_SZ, "Player")
            winreg.CloseKey(key)
            ck = winreg.CreateKey(winreg.HKEY_CURRENT_USER, k + r"\command")
            winreg.SetValueEx(ck, "", 0, winreg.REG_SZ, '%s "%%1"' % " ".join('"%s"' % p for p in exe))
            winreg.CloseKey(ck)
        else:
            for sub in (k + r"\command", k):
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
                except OSError:
                    pass
    # Odeslat do
    sendto = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\SendTo", VERB + ".lnk")
    if not on and os.path.exists(sendto):
        try:
            os.remove(sendto)
        except OSError:
            pass


# ------------------------------------------------------------------ Linux
def _home(*p):
    return os.path.join(os.path.expanduser("~"), *p)


def _lin_paths():
    return {
        "kio": _home(".local/share/kio/servicemenus/fototisk.desktop"),
        "nemo": _home(".local/share/nemo/actions/fototisk.nemo_action"),
        "nautilus": _home(".local/share/nautilus/scripts/Vytisknout fotky"),
    }


def _lin_system():
    return any(os.path.exists(f) for f in SYSTEM_FILES)


def _lin_enabled():
    return _lin_system() or os.path.exists(_lin_paths()["kio"])


def _write(path, text, exe=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if exe:
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def _lin_set(on):
    p = _lin_paths()
    if not on:
        for f in p.values():
            if os.path.exists(f):
                os.remove(f)
        return
    cmd = _quote(_cmd())
    _write(p["kio"], "[Desktop Entry]\nType=Service\nMimeType=%s\nActions=fototisk\nX-KDE-Priority=TopLevel\n\n"
           "[Desktop Action fototisk]\nName=Vytisknout fotky…\nName[en]=Print photos…\nIcon=document-print\n"
           "Exec=%s %%F\n" % (MIMES, cmd), exe=True)
    _write(p["nemo"], "[Nemo Action]\nName=Vytisknout fotky…\nExec=%s %%F\nIcon-Name=document-print\n"
           "Selection=notnone\nExtensions=jpg;jpeg;png;webp;tif;tiff;bmp;gif;heic;avif;\n" % cmd)
    if os.path.isdir(_home(".local/share/nautilus")):
        _write(p["nautilus"], '#!/bin/bash\nIFS=$\'\\n\'\nF=($NAUTILUS_SCRIPT_SELECTED_FILE_PATHS)\nexec %s "${F[@]}"\n' % cmd, exe=True)


# ------------------------------------------------------------------ API
def is_enabled():
    try:
        return _win_enabled() if WIN else _lin_enabled()
    except Exception:
        return False


def is_system():
    """Nainstalováno instalátorem / balíčkem – uživatel to tu nevypíná."""
    try:
        return _win_system() if WIN else _lin_system()
    except Exception:
        return False


def set_enabled(on):
    if WIN:
        _win_set(on)
    else:
        _lin_set(on)
