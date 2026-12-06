@echo off
chcp 65001 >nul
rmdir /s /q "%LOCALAPPDATA%\FotoTisk" 2>nul
reg delete "HKCU\Software\Classes\SystemFileAssociations\image\shell\FotoTisk" /f >nul 2>&1
reg delete "HKCU\Software\Classes\Directory\shell\FotoTisk" /f >nul 2>&1
powershell -NoProfile -Command ^
 "foreach($p in @([Environment]::GetFolderPath('SendTo'), [Environment]::GetFolderPath('Programs'))){ Remove-Item -ErrorAction SilentlyContinue (Join-Path $p 'Vytisknout fotky (FotoTisk).lnk') }"
echo FotoTisk odinstalovan.
pause
