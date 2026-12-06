@echo off
chcp 65001 >nul
REM Vse v jednom pro Windows: sestavi FotoTisk.exe + Setup.exe (NSIS), nahraje zdrojaky na GitHub
REM a prida je do releasu vX.Y.Z (release vytvori, pokud jeste neexistuje).
cd /d "%~dp0"
set REPO=krovak1/fototisk
for /f "tokens=3 delims= " %%v in ('findstr /b /c:"VERSION = " fototisk.py') do set VER=%%~v
where gh >nul 2>&1 || winget install --id GitHub.cli -e --accept-package-agreements --accept-source-agreements
where gh >nul 2>&1 || set "PATH=%PATH%;%ProgramFiles%\GitHub CLI"
gh auth status >nul 2>&1 || gh auth login -w -p https
gh auth status 2>&1 | findstr /c:"workflow" >nul || gh auth refresh -h github.com -s workflow
gh auth setup-git >nul 2>&1

if not exist "dist\FotoTisk-%VER%-Setup.exe" call build-windows.bat

echo == Nahravam zdrojove kody ==
if not exist .git (git init -q & git branch -M main)
git remote get-url origin >nul 2>&1 || git remote add origin https://github.com/%REPO%.git
git fetch -q origin main 2>nul && git reset -q --soft origin/main
git add -A
git -c user.name="Marek Chromý" -c user.email="marekchromy@seznam.cz" commit -qm "FotoTisk %VER%"
git push -u origin main

echo == Release v%VER% ==
setlocal enabledelayedexpansion
set FILES=
for %%f in ("dist\FotoTisk-%VER%-Setup.exe" "dist\FotoTisk-%VER%-portable.exe") do if exist %%f set FILES=!FILES! %%f
gh release view v%VER% -R %REPO% >nul 2>&1 && (
  gh release upload v%VER% !FILES! -R %REPO% --clobber
) || (
  gh release create v%VER% !FILES! -R %REPO% -t "FotoTisk %VER%" -F RELEASE_NOTES.md --target main
)
echo Hotovo: https://github.com/%REPO%/releases/tag/v%VER%
pause
