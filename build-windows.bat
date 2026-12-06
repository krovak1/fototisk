@echo off
chcp 65001 >nul
REM Sestavi FotoTisk.exe (PyInstaller) a instalator FotoTisk-X.Y.Z-Setup.exe (NSIS) do slozky dist\
cd /d "%~dp0"
for /f "tokens=3 delims= " %%v in ('findstr /b /c:"VERSION = " fototisk.py') do set VER=%%~v
echo == FotoTisk %VER% ==
python -m pip install --upgrade PyQt6 pyinstaller || (echo Chybi Python 3 - https://python.org & pause & exit /b 1)
python -m PyInstaller --noconfirm --clean --onefile --windowed --name FotoTisk --icon fototisk.ico --add-data "fototisk.svg;." fototisk.py || (pause & exit /b 1)

set MAKENSIS=
where makensis >nul 2>&1 && set MAKENSIS=makensis
if not defined MAKENSIS if exist "%ProgramFiles(x86)%\NSIS\makensis.exe" set "MAKENSIS=%ProgramFiles(x86)%\NSIS\makensis.exe"
if not defined MAKENSIS if exist "%ProgramFiles%\NSIS\makensis.exe" set "MAKENSIS=%ProgramFiles%\NSIS\makensis.exe"
if not defined MAKENSIS (
  echo Instaluji NSIS...
  winget install --id NSIS.NSIS -e --accept-package-agreements --accept-source-agreements
  if exist "%ProgramFiles(x86)%\NSIS\makensis.exe" set "MAKENSIS=%ProgramFiles(x86)%\NSIS\makensis.exe"
)
if not defined MAKENSIS (echo NSIS nenalezen - instalator nevytvoren, hotove je jen dist\FotoTisk.exe & pause & exit /b 0)
"%MAKENSIS%" /DVERSION=%VER% installer.nsi || (pause & exit /b 1)
copy /y dist\FotoTisk.exe "dist\FotoTisk-%VER%-portable.exe" >nul
echo.
echo Hotovo:
echo   dist\FotoTisk-%VER%-Setup.exe     (instalator + kontextove menu)
echo   dist\FotoTisk-%VER%-portable.exe  (bez instalace)
pause
