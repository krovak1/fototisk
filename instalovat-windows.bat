@echo off
chcp 65001 >nul
REM FotoTisk - instalace pro Windows 10/11
REM  - PyQt6
REM  - polozka "Vytisknout fotky (FotoTisk)" v kontextovem menu obrazku a slozek
REM  - polozka "Odeslat do > Vytisknout fotky (FotoTisk)" + zastupce v nabidce Start
cd /d "%~dp0"
python -m pip install --user PyQt6 || (echo Chybi Python 3 - stahnete z https://python.org & pause & exit /b 1)
set PYW=
for /f "delims=" %%i in ('where pythonw') do if not defined PYW set "PYW=%%i"
if not defined PYW (echo Nenalezen pythonw.exe & pause & exit /b 1)
set "TARGET=%LOCALAPPDATA%\FotoTisk"
mkdir "%TARGET%" 2>nul
copy /y fototisk.py "%TARGET%\" >nul
copy /y fototisk.svg "%TARGET%\" >nul

REM --- kontextove menu (pro aktualniho uzivatele, bez admin prav)
for %%K in ("SystemFileAssociations\image" "Directory") do (
  reg add "HKCU\Software\Classes\%%~K\shell\FotoTisk" /ve /d "Vytisknout fotky (FotoTisk)" /f >nul
  reg add "HKCU\Software\Classes\%%~K\shell\FotoTisk" /v Icon /d "%SystemRoot%\System32\imageres.dll,51" /f >nul
  reg add "HKCU\Software\Classes\%%~K\shell\FotoTisk" /v MultiSelectModel /d Player /f >nul
  reg add "HKCU\Software\Classes\%%~K\shell\FotoTisk\command" /ve /d "\"%PYW%\" \"%TARGET%\fototisk.py\" \"%%1\"" /f >nul
)

REM --- Odeslat do + nabidka Start
powershell -NoProfile -Command ^
 "$s=(New-Object -ComObject WScript.Shell);" ^
 "foreach($p in @([Environment]::GetFolderPath('SendTo'), [Environment]::GetFolderPath('Programs'))){" ^
 " $l=$s.CreateShortcut((Join-Path $p 'Vytisknout fotky (FotoTisk).lnk'));" ^
 " $l.TargetPath='%PYW%'; $l.Arguments='\"%TARGET%\fototisk.py\"'; $l.IconLocation='%SystemRoot%\System32\imageres.dll,51'; $l.Save() }"
echo.
echo Hotovo.
echo  Windows 10: prave tlacitko na fotky / slozku - "Vytisknout fotky (FotoTisk)"
echo  Windows 11: prave tlacitko - "Zobrazit dalsi moznosti" (Shift+F10) - "Vytisknout fotky (FotoTisk)"
echo  Vsude:      prave tlacitko - Odeslat do - "Vytisknout fotky (FotoTisk)"
pause
