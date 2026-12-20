@echo off
chcp 65001 >nul
rem Spusteni ze zdrojaku (pro vyvoj). Hotovy program bez Pythonu: dist\FotoTisk-X.Y.Z-setup.exe
cd /d "%~dp0"
python -c "import PyQt6" 2>nul || python -m pip install --user PyQt6 || (echo Chybi Python 3 - https://python.org & pause & exit /b 1)
start "" pythonw "%~dp0fototisk.py" %*
