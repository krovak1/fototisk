; Soubor musí zůstat v UTF-8 s BOM – bez něj NSIS na Windows čte text jako windows-1252.
; Instalátor FotoTisku pro Windows (64bit).  makensis -DVER=1.3.0 -DSRC=<složka s FotoTisk.exe> -DOUT=<soubor.exe> fototisk.nsi
Unicode true
SetCompressor /SOLID lzma
!include "MUI2.nsh"
!include "x64.nsh"
!define REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\FotoTisk"
!define VERB "Vytisknout fotky (FotoTisk)"

Name "FotoTisk ${VER}"
OutFile "${OUT}"
InstallDir "$PROGRAMFILES64\FotoTisk"
InstallDirRegKey HKLM "${REG}" "InstallLocation"
RequestExecutionLevel admin
ManifestDPIAware true
VIProductVersion "${VER}.0"
VIAddVersionKey /LANG=0 "ProductName" "FotoTisk"
VIAddVersionKey /LANG=0 "FileDescription" "Instalátor aplikace FotoTisk"
VIAddVersionKey /LANG=0 "FileVersion" "${VER}"
VIAddVersionKey /LANG=0 "CompanyName" "Marek Chromý"
VIAddVersionKey /LANG=0 "LegalCopyright" "MIT"

!define MUI_ICON "fototisk.ico"
!define MUI_UNICON "fototisk.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION RunApp
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Czech"
!insertmacro MUI_LANGUAGE "English"

LangString S_APP ${LANG_CZECH} "FotoTisk"
LangString S_APP ${LANG_ENGLISH} "FotoTisk"
LangString S_MENU ${LANG_CZECH} "Položka v kontextovém menu fotek a složek"
LangString S_MENU ${LANG_ENGLISH} "Context menu entry for photos and folders"
LangString S_SENDTO ${LANG_CZECH} "Odeslat do → Vytisknout fotky"
LangString S_SENDTO ${LANG_ENGLISH} "Send to → Print photos"
LangString S_DESK ${LANG_CZECH} "Ikona na ploše"
LangString S_DESK ${LANG_ENGLISH} "Desktop icon"
LangString S_64 ${LANG_CZECH} "FotoTisk vyžaduje 64bitové Windows 10 nebo 11."
LangString S_64 ${LANG_ENGLISH} "FotoTisk requires 64-bit Windows 10 or 11."

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "$(S_64)" /SD IDOK
    Abort
  ${EndIf}
  SetRegView 64
FunctionEnd
Function un.onInit
  SetRegView 64
FunctionEnd

; Aplikaci spustí Průzkumník, aby neběžela s právy správce po instalátoru.
Function RunApp
  Exec '"$WINDIR\explorer.exe" "$INSTDIR\FotoTisk.exe"'
FunctionEnd

!macro CLOSEAPP
  nsExec::Exec '"$SYSDIR\taskkill.exe" /F /IM FotoTisk.exe'
  Pop $0
  Sleep 400
!macroend

!macro ADDVERB ROOT
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "" "${VERB}"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "Icon" "$INSTDIR\FotoTisk.exe,0"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "MultiSelectModel" "Player"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk\command" "" '"$INSTDIR\FotoTisk.exe" "%1"'
!macroend

Section "$(S_APP)" SEC_APP
  SectionIn RO
  SetShellVarContext all
  !insertmacro CLOSEAPP
  RMDir /r "$INSTDIR\_internal"
  SetOutPath "$INSTDIR"
  File /r "${SRC}\*.*"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  CreateShortcut "$SMPROGRAMS\FotoTisk.lnk" "$INSTDIR\FotoTisk.exe"
  WriteRegStr HKLM "${REG}" "DisplayName" "FotoTisk"
  WriteRegStr HKLM "${REG}" "DisplayVersion" "${VER}"
  WriteRegStr HKLM "${REG}" "Publisher" "Marek Chromý"
  WriteRegStr HKLM "${REG}" "DisplayIcon" "$INSTDIR\FotoTisk.exe"
  WriteRegStr HKLM "${REG}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${REG}" "URLInfoAbout" "https://github.com/krovak1/fototisk"
  WriteRegStr HKLM "${REG}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKLM "${REG}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKLM "${REG}" "NoModify" 1
  WriteRegDWORD HKLM "${REG}" "NoRepair" 1
  SectionGetSize ${SEC_APP} $0
  WriteRegDWORD HKLM "${REG}" "EstimatedSize" $0
SectionEnd

Section "$(S_MENU)" SEC_MENU
  !insertmacro ADDVERB "SystemFileAssociations\image"
  !insertmacro ADDVERB "Directory"
SectionEnd

Section "$(S_SENDTO)" SEC_SENDTO
  SetShellVarContext current
  CreateShortcut "$SENDTO\${VERB}.lnk" "$INSTDIR\FotoTisk.exe"
SectionEnd

Section /o "$(S_DESK)" SEC_DESK
  SetShellVarContext all
  CreateShortcut "$DESKTOP\FotoTisk.lnk" "$INSTDIR\FotoTisk.exe"
SectionEnd

Section "Uninstall"
  !insertmacro CLOSEAPP
  DeleteRegKey HKLM "Software\Classes\SystemFileAssociations\image\shell\FotoTisk"
  DeleteRegKey HKLM "Software\Classes\Directory\shell\FotoTisk"
  DeleteRegKey HKCU "Software\Classes\SystemFileAssociations\image\shell\FotoTisk"
  DeleteRegKey HKCU "Software\Classes\Directory\shell\FotoTisk"
  ; maže se jen to, co nainstaloval instalátor – ne celá zvolená složka
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\FotoTisk.exe"
  Delete "$INSTDIR\LICENSE.txt"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  SetShellVarContext all
  Delete "$SMPROGRAMS\FotoTisk.lnk"
  Delete "$DESKTOP\FotoTisk.lnk"
  SetShellVarContext current
  Delete "$SENDTO\${VERB}.lnk"
  DeleteRegKey HKLM "${REG}"
SectionEnd
