@echo off
chcp 65001 >nul
REM Sestavi samostatny FotoTisk.exe (PyInstaller) do slozky dist\
cd /d "%~dp0"
python -m pip install --user PyQt6 pyinstaller || (pause & exit /b 1)
python -m PyInstaller --noconfirm --onefile --windowed --name FotoTisk --add-data "fototisk.svg;." fototisk.py
echo.
echo Hotovo: dist\FotoTisk.exe  (zastupce do shell:sendto = polozka "Odeslat do")
pause
