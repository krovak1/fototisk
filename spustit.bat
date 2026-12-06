@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -c "import PyQt6" 2>nul || (
  echo Instaluji PyQt6...
  python -m pip install --user PyQt6 || (echo Chybi Python 3 - stahnete z https://python.org & pause & exit /b 1)
)
start "" pythonw "%~dp0fototisk.py" %*
