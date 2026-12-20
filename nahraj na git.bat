@echo off
chcp 65001 >nul
rem VSE V JEDNOM pro Windows: sestavi FotoTisk setup.exe + portable.zip (build.bat), nahraje zdrojaky
rem na GitHub (krovak1/fototisk) a prida soubory do vydani vX.Y.Z.
setlocal enabledelayedexpansion
cd /d "%~dp0"
set REPO=krovak1/fototisk
for /f %%v in ('python -c "import sys;sys.path.insert(0,'.');from fototisk_app.config import VERSION;print(VERSION)"') do set VER=%%v
if "%VER%"=="" ( echo Chybi Python 3 - https://python.org & pause & exit /b 1 )
where gh >nul 2>&1 || winget install --id GitHub.cli -e --accept-package-agreements --accept-source-agreements
where gh >nul 2>&1 || set "PATH=%PATH%;%ProgramFiles%\GitHub CLI"
gh auth status >nul 2>&1 || gh auth login -w -p https -s workflow
gh auth status 2>&1 | findstr /c:"workflow" >nul || gh auth refresh -h github.com -s workflow
gh auth setup-git >nul 2>&1

if not exist "dist\FotoTisk-%VER%-setup.exe" call build.bat || ( pause & exit /b 1 )

echo == Nahravam zdrojove kody ==
if not exist .git ( git init -q & git branch -M main )
git remote get-url origin >nul 2>&1 || git remote add origin https://github.com/%REPO%.git
git fetch -q origin main 2>nul && git reset -q --soft origin/main
git add -A
git -c user.name="Marek Chromý" -c user.email="marekchromy@seznam.cz" commit -qm "FotoTisk %VER%"
git push -u origin main

echo == Vydani v%VER% ==
set FILES=
for %%f in (dist\FotoTisk-%VER%-setup.exe dist\FotoTisk-%VER%-portable.zip) do if exist %%f set FILES=!FILES! %%f
gh release view v%VER% -R %REPO% >nul 2>&1
if errorlevel 1 (
  gh release create v%VER% !FILES! -R %REPO% -t "FotoTisk %VER%" --target main --generate-notes
) else (
  gh release upload v%VER% !FILES! -R %REPO% --clobber
)
echo Hotovo: https://github.com/%REPO%/releases/tag/v%VER%
pause
