; FotoTisk – NSIS instalátor pro Windows 10/11
; Sestavení: build-windows.bat  (nebo: makensis /DVERSION=1.2.0 installer.nsi)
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
InstallDirRegKey HKLM "${UNINSTKEY}" "InstallLocation"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
BrandingText "${APPNAME} ${VERSION}"

!include "MUI2.nsh"
!define MUI_ICON "fototisk.ico"
!define MUI_UNICON "fototisk.ico"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\FotoTisk.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Spustit FotoTisk"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Czech"

!macro ADDVERB ROOT
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "" "${VERB}"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "Icon" "$INSTDIR\FotoTisk.exe,0"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk" "MultiSelectModel" "Player"
  WriteRegStr HKLM "Software\Classes\${ROOT}\shell\FotoTisk\command" "" '"$INSTDIR\FotoTisk.exe" "%1"'
!macroend

Section "FotoTisk (povinné)" SecMain
  SectionIn RO
  SetOutPath "$INSTDIR"
  File "dist\FotoTisk.exe"
  File "fototisk.ico"
  File "README.md"
  WriteUninstaller "$INSTDIR\Odinstalovat.exe"
  SetShellVarContext all
  CreateShortcut "$SMPROGRAMS\FotoTisk.lnk" "$INSTDIR\FotoTisk.exe" "" "$INSTDIR\FotoTisk.exe" 0
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\FotoTisk.exe"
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
  CreateShortcut "$SENDTO\${VERB}.lnk" "$INSTDIR\FotoTisk.exe" "" "$INSTDIR\FotoTisk.exe" 0
SectionEnd

Section "Zástupce na ploše" SecDesk
  SetShellVarContext all
  CreateShortcut "$DESKTOP\FotoTisk.lnk" "$INSTDIR\FotoTisk.exe" "" "$INSTDIR\FotoTisk.exe" 0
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
  Delete "$INSTDIR\FotoTisk.exe"
  Delete "$INSTDIR\fototisk.ico"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\Odinstalovat.exe"
  RMDir "$INSTDIR"
SectionEnd
