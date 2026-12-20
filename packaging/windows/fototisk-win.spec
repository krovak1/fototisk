# PyInstaller: FotoTisk.exe + všechny knihovny (Python, PyQt6, Qt) v jedné složce – Python se neinstaluje.
import os
import re

ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
with open(os.path.join(ROOT, "fototisk_app", "config.py"), encoding="utf-8") as f:
    VER = re.search(r'VERSION = "([^"]+)"', f.read()).group(1)
NUM = tuple((list(map(int, VER.split("."))) + [0] * 4)[:4])
ICON = os.path.join(SPECPATH, "fototisk.ico")


def info(exe):
    from PyInstaller.utils.win32.versioninfo import (VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable,
                                                     StringStruct, VarFileInfo, VarStruct)
    s = [StringStruct(k, v) for k, v in (
        ("CompanyName", "Marek Chromý"), ("FileDescription", "FotoTisk – tisk fotografií"), ("FileVersion", VER),
        ("LegalCopyright", "MIT"), ("OriginalFilename", exe), ("ProductName", "FotoTisk"),
        ("ProductVersion", VER))]
    return VSVersionInfo(ffi=FixedFileInfo(filevers=NUM, prodvers=NUM), kids=[
        StringFileInfo([StringTable("040504B0", s)]), VarFileInfo([VarStruct("Translation", [0x0405, 1200])])])


a = Analysis([os.path.join(ROOT, "fototisk.py")], pathex=[ROOT],
             hiddenimports=["PyQt6.QtSvg", "PyQt6.QtPrintSupport", "PyQt6.QtNetwork"],
             excludes=["tkinter", "unittest", "pydoc", "test", "PyQt6.QtQml", "PyQt6.QtQuick", "PyQt6.QtPdf",
                       "PyQt6.QtMultimedia", "PyQt6.QtWebEngineCore", "PyQt6.QtOpenGL", "PyQt6.QtDBus"])
# softwarové OpenGL se nepoužívá (20 MB); z překladů stačí čeština a angličtina
# ani PDF jako obrázek (qpdf + Qt6Pdf) – PDF se jen vytváří, ne čte
SKIP = {"opengl32sw.dll", "qpdf.dll", "qt6pdf.dll"}
a.binaries = [b for b in a.binaries if os.path.basename(b[0]).lower() not in SKIP]
a.datas = [d for d in a.datas if "translations" not in d[0].replace("\\", "/")
           or os.path.basename(d[0]) in ("qtbase_cs.qm", "qtbase_en.qm")]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="FotoTisk", console=False, icon=ICON,
          version=info("FotoTisk.exe"), upx=False)
COLLECT(exe, a.binaries, a.datas, name="FotoTisk", upx=False)
