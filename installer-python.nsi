; FotoTisk – NSIS instalátor využívající Python (sestavitelný i na Linuxu: makensis installer-python.nsi)
; Python 3 + PyQt6 se doinstalují automaticky (winget + pip).
; Samostatnou verzi bez Pythonu (PyInstaller) dělá installer.nsi / build-windows.bat.
Unicode true
!ifndef VERSION
  !define VERSION "1.2.0"
!endif
!define APPNAME "FotoTisk"
!define PUBLISHER "Marek Chromý"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\FotoTisk"
!define VERB "Vytisknout fotky (FotoTisk)"

Name "${APPNAME} ${VERSION}"
OutFile "dist\FotoTisk-${VERSION}-Setup.exe"
InstallDir "$PROGRAMFILES64\FotoTisk"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
BrandingText "${APPNAME} ${VERSION}"
Var PYW

!include "MUI2.nsh"
!include "LogicLib.nsh"
!define MUI_ICON "fototisk.ico"
!define MUI_UNICON "fototisk.ico"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION RunApp
!define MUI_FINISHPAGE_RUN_TEXT "Spustit FotoTisk"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Czech"

Function FindPython
  StrCpy $PYW ""
  ${If} ${FileExists} "$WINDIR\pyw.exe"
    StrCpy $PYW "$WINDIR\pyw.exe"
  ${Else}
    nsExec::ExecToStack 'cmd /c where pythonw'
    Pop $0
    Pop $1
    ${If} $0 == 0
      ; první řádek výstupu
      StrCpy $2 0
      loop:
        StrCpy $3 $1 1 $2
        ${If} $3 == "$\r"
        ${OrIf} $3 == "$\n"
        ${OrIf} $3 == ""
          StrCpy $PYW $1 $2
          Goto done
        ${EndIf}
        IntOp $2 $2 + 1
        Goto loop
      done:
    ${EndIf}
  ${EndIf}
FunctionEnd

Function RunApp
  ExecShell "" "$PYW" '"$INSTDIR\fototisk-start.pyw"'
FunctionEnd

!macro ADDVERB ROOT
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "" "${VERB}"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "Icon" "$INSTDIR\fototisk.ico"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "MultiSelectModel" "Player"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk\command" "" '"$PYW" "$INSTDIR\fototisk-start.pyw" "%1"'
!macroend

Section "FotoTisk (povinné)" SecMain
  SectionIn RO
  Call FindPython
  ${If} $PYW == ""
    MessageBox MB_YESNO|MB_ICONQUESTION "FotoTisk potřebuje Python 3, který není nainstalován.$\n$\nNainstalovat ho teď automaticky (winget)?" IDYES +2
      Abort "Instalace zrušena – nainstalujte Python 3 z python.org a spusťte instalátor znovu."
    DetailPrint "Instaluji Python 3.12 (winget)…"
    nsExec::ExecToLog 'winget install -e --id Python.Python.3.12 --scope machine --silent --accept-package-agreements --accept-source-agreements'
    Call FindPython
    ${If} $PYW == ""
      ${If} ${FileExists} "$PROGRAMFILES64\Python312\pythonw.exe"
        StrCpy $PYW "$PROGRAMFILES64\Python312\pythonw.exe"
      ${Else}
        MessageBox MB_ICONSTOP "Python se nepodařilo nainstalovat. Nainstalujte ho z https://python.org a spusťte instalátor znovu."
        Abort
      ${EndIf}
    ${EndIf}
  ${EndIf}
  DetailPrint "Python: $PYW"
  SetOutPath "$INSTDIR"
  File "fototisk.py"
  File "fototisk-start.pyw"
  File "fototisk.svg"
  File "fototisk.ico"
  File "README.md"
  DetailPrint "Instaluji PyQt6…"
  ${If} $PYW == "$WINDIR\pyw.exe"
    nsExec::ExecToLog '"$WINDIR\py.exe" -3 -m pip install --upgrade PyQt6'
  ${Else}
    StrCpy $0 $PYW -5
    nsExec::ExecToLog '"$0.exe" -m pip install --upgrade PyQt6'
  ${EndIf}
  WriteUninstaller "$INSTDIR\Odinstalovat.exe"
  SetShellVarContext all
  CreateShortcut "$SMPROGRAMS\FotoTisk.lnk" "$PYW" '"$INSTDIR\fototisk-start.pyw"' "$INSTDIR\fototisk.ico" 0
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\fototisk.ico"
  WriteRegStr HKLM "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTKEY}" "UninstallString" '"$INSTDIR\Odinstalovat.exe"'
  WriteRegStr HKLM "${UNINSTKEY}" "URLInfoAbout" "https://github.com/krovak1/fototisk"
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoRepair" 1
SectionEnd

Section "Položka v kontextovém menu (fotky a složky)" SecMenu
  !insertmacro ADDVERB "SystemFileAssociations\image"
  !insertmacro ADDVERB "Directory"
SectionEnd

Section "Odeslat do → Vytisknout fotky" SecSendTo
  SetShellVarContext current
  CreateShortcut "$SENDTO\${VERB}.lnk" "$PYW" '"$INSTDIR\fototisk-start.pyw"' "$INSTDIR\fototisk.ico" 0
SectionEnd

Section /o "Zástupce na ploše" SecDesk
  SetShellVarContext all
  CreateShortcut "$DESKTOP\FotoTisk.lnk" "$PYW" '"$INSTDIR\fototisk-start.pyw"' "$INSTDIR\fototisk.ico" 0
SectionEnd

Section "Uninstall"
  DeleteRegKey HKLM "Software\Classes\SystemFileAssociations\image\shell\FotoTisk"
  DeleteRegKey HKLM "Software\Classes\Directory\shell\FotoTisk"
  DeleteRegKey HKLM "${UNINSTKEY}"
  SetShellVarContext all
  Delete "$SMPROGRAMS\FotoTisk.lnk"
  Delete "$DESKTOP\FotoTisk.lnk"
  SetShellVarContext current
  Delete "$SENDTO\${VERB}.lnk"
  RMDir /r "$INSTDIR"
SectionEnd
