; Poy Poy - Windows installer (NSIS 3, built on Linux by
; scripts/package_windows.sh; do not run makensis on this file by hand without
; the defines below).
;
;   /DAPP_VERSION=0.1.0          version shown to the player
;   /DAPP_VERSION4=0.1.0.0       the same as four numbers
;   /DPAYLOAD=<dir>              the program folder to install (unpacked package)
;   /DOUTFILE=<file.exe>         installer to write
;   /DUNLIST=<file.nsh>          uninstall list from gen_nsis_lists.py
;   /DICON=<file.ico>
;   /DSTUB=x86-unicode|amd64-unicode
;   /DSTANDALONE                 set for the private variant (wording only)
;
; Design, and why:
; - Per-user install, no administrator rights, so no UAC prompt:
;   RequestExecutionLevel user, files under %LOCALAPPDATA%\Programs, shortcuts
;   and the uninstall entry under the current user (HKCU).
; - The game keeps saves and settings in its own folder (beside the exe). That
;   is why the folder must be writable by the player and must NOT be Program
;   Files. Installing over an older version keeps them (files are replaced,
;   nothing is wiped first).
; - The uninstaller removes the program files only. Saves and settings stay
;   unless the player ticks the box (or passes /DELETEUSERDATA with /S).

Unicode true
Target ${STUB}
SetCompressor /SOLID lzma
SetCompressorDictSize 32
RequestExecutionLevel user
ManifestDPIAware true

!define APP_NAME "Poy Poy"
!define APP_EXE "PoyPoy_Recompiled.exe"
!define APP_KEY "PoyPoyRecompiled"
!define UNINST_REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_KEY}"

Name "${APP_NAME}"
OutFile "${OUTFILE}"
InstallDir "$LOCALAPPDATA\Programs\${APP_NAME}"
InstallDirRegKey HKCU "Software\${APP_KEY}" "InstallDir"
BrandingText "${APP_NAME} ${APP_VERSION}"
ShowInstDetails nevershow
ShowUninstDetails nevershow

VIProductVersion "${APP_VERSION4}"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "FileDescription" "${APP_NAME} Setup"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "CompanyName" "Poy Poy fan project (unofficial)"
VIAddVersionKey "LegalCopyright" "Unofficial fan project. Poy Poy (c) 1997 Konami. Not affiliated with Konami."

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_ABORTWARNING

!define MUI_WELCOMEPAGE_TITLE "${APP_NAME} ${APP_VERSION}"
!ifdef STANDALONE
  !define MUI_WELCOMEPAGE_TEXT "This installs Poy Poy on this computer, for your Windows user only. No administrator password is needed.$\r$\n$\r$\nThe game is complete: after the installation just press PLAY.$\r$\n$\r$\nPRIVATE COPY: this installer contains the game's data. It is for personal use and must not be passed on or uploaded.$\r$\n$\r$\nClick Next to continue."
!else
  !define MUI_WELCOMEPAGE_TEXT "This installs Poy Poy on this computer, for your Windows user only. No administrator password is needed.$\r$\n$\r$\nThe game data file is not included. It is one file, poypoy.chd, made from your own copy of Poy Poy (USA). The first time you start, the game shows the folder to put it in.$\r$\n$\r$\nClick Next to continue."
!endif
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Start ${APP_NAME} now"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_COMPONENTS
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Section "${APP_NAME} (required)" SecMain
  SectionIn RO
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  SetOverwrite on
  File /r "${PAYLOAD}\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$SMPROGRAMS\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
  WriteRegStr HKCU "Software\${APP_KEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_REG}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKCU "${UNINST_REG}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "${UNINST_REG}" "Publisher" "Poy Poy fan project (unofficial)"
  WriteRegStr HKCU "${UNINST_REG}" "DisplayIcon" "$INSTDIR\${APP_EXE}"
  WriteRegStr HKCU "${UNINST_REG}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_REG}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINST_REG}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNINST_REG}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_REG}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNINST_REG}" "EstimatedSize" "$0"
SectionEnd

Section "Desktop shortcut" SecDesktop
  SetShellVarContext current
  CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} "The game, with a shortcut in the Start menu."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} "A shortcut on the desktop."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; ---------------------------------------------------------------- uninstall

Section "un.${APP_NAME} (program files)" UnSecMain
  SectionIn RO
  SetShellVarContext current
  Delete "$SMPROGRAMS\${APP_NAME}.lnk"
  Delete "$DESKTOP\${APP_NAME}.lnk"
  !include "${UNLIST}"
  ; Scratch files the program writes while running (not saves, not settings).
  RMDir /r "$INSTDIR\cache"
  RMDir /r "$INSTDIR\overlay_captures.json.d"
  Delete "$INSTDIR\overlay_captures.json"
  Delete "$INSTDIR\psx_last_run_report.json"
  Delete "$INSTDIR\psx_freeze_heartbeat.json"
  Delete "$INSTDIR\psx_freeze_dump_*.json"
  Delete "$INSTDIR\psx_crash.txt"
  Delete "$INSTDIR\psx_screenshot.bmp"
  Delete "$INSTDIR\starvation_dump.jsonl"
  Delete "$INSTDIR\.psxrecomp_write_probe"
  Delete "$INSTDIR\Uninstall.exe"
  DeleteRegKey HKCU "${UNINST_REG}"
  DeleteRegKey HKCU "Software\${APP_KEY}"
  RMDir "$INSTDIR\gamedata"
  ; Removed only if empty, i.e. when no saves or settings are left in it.
  RMDir "$INSTDIR"
SectionEnd

Section /o "un.Also delete my saves and settings" UnSecData
  ; Known player files only, by name: never a blind recursive delete of the
  ; install folder (a player may have installed into a folder with other things).
  RMDir /r "$INSTDIR\saves"
  RMDir /r "$INSTDIR\mods"
  Delete "$INSTDIR\settings.toml"
  Delete "$INSTDIR\settings.toml.bak"
  Delete "$INSTDIR\disc.cfg"
  Delete "$INSTDIR\bios.cfg"
  Delete "$INSTDIR\rom.cfg"
  Delete "$INSTDIR\input.ini"
  Delete "$INSTDIR\keybinds.ini"
  Delete "$INSTDIR\imgui.ini"
  Delete "$INSTDIR\launcher-window.ini"
  ; A game data file the player put there himself is not a save: it stays.
  RMDir "$INSTDIR\gamedata"
  RMDir "$INSTDIR"
SectionEnd

!insertmacro MUI_UNFUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${UnSecMain} "Removes the program and its shortcuts. Your saves and settings stay in the folder."
  !insertmacro MUI_DESCRIPTION_TEXT ${UnSecData} "Tick this only if you never want your saved games back."
!insertmacro MUI_UNFUNCTION_DESCRIPTION_END

Function un.onInit
  ; Silent uninstall keeps the saves unless /DELETEUSERDATA is given.
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/DELETEUSERDATA" $1
  ${IfNot} ${Errors}
    SectionGetFlags ${UnSecData} $2
    IntOp $2 $2 | ${SF_SELECTED}
    SectionSetFlags ${UnSecData} $2
  ${EndIf}
FunctionEnd
