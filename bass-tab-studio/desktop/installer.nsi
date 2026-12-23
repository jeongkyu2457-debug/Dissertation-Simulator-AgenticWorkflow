Unicode true
!include "MUI2.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\BassTabStudio"
Name "베이스 타브 스튜디오"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\BassTabStudio"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "${STAGE}\icon.ico"
!define MUI_UNICON "${STAGE}\icon.ico"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION Launch
!define MUI_FINISHPAGE_RUN_TEXT "베이스 타브 스튜디오 실행"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Korean"
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1042 "ProductName" "Bass Tab Studio"
VIAddVersionKey /LANG=1042 "FileDescription" "Bass Tab Studio Setup"
VIAddVersionKey /LANG=1042 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=1042 "LegalCopyright" ""

Function Launch
  Exec '"$INSTDIR\python\pythonw.exe" -I "$INSTDIR\app.py"'
FunctionEnd

!macro StopRunning
  IfFileExists "$INSTDIR\python\pythonw.exe" 0 +2
    ExecWait '"$INSTDIR\python\pythonw.exe" -I "$INSTDIR\app.py" --quit'
!macroend

Section
  !insertmacro StopRunning
  RMDir /r "$INSTDIR\python"
  SetOutPath "$INSTDIR"
  File /r "${STAGE}/*"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  CreateShortcut "$DESKTOP\베이스 타브 스튜디오.lnk" "$INSTDIR\python\pythonw.exe" '-I "$INSTDIR\app.py"' "$INSTDIR\icon.ico"
  CreateShortcut "$SMPROGRAMS\베이스 타브 스튜디오.lnk" "$INSTDIR\python\pythonw.exe" '-I "$INSTDIR\app.py"' "$INSTDIR\icon.ico"
  WriteRegStr HKCU "${KEY}" "DisplayName" "베이스 타브 스튜디오"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\icon.ico"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  !insertmacro StopRunning
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\models"
  RMDir /r "$INSTDIR\licenses"
  RMDir /r "$INSTDIR\__pycache__"
  Delete "$INSTDIR\app.py"
  Delete "$INSTDIR\separator.py"
  Delete "$INSTDIR\index.html"
  Delete "$INSTDIR\icon.ico"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\베이스 타브 스튜디오.lnk"
  Delete "$SMPROGRAMS\베이스 타브 스튜디오.lnk"
  Delete "$LOCALAPPDATA\BassTabStudio\log.txt"
  RMDir "$LOCALAPPDATA\BassTabStudio"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
