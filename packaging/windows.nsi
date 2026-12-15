Unicode true
Name "Quest Cast"
OutFile "../dist/Quest-Cast-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Quest Cast"
RequestExecutionLevel user
SetCompressor zlib
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
Section
  SetOutPath "$INSTDIR"
  File /r "stage/windows/*"
  CreateShortcut "$SMPROGRAMS\Quest Cast.lnk" "$INSTDIR\python\pythonw.exe" '$\"$INSTDIR\app.py$\"'
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\QuestCast" "DisplayName" "Quest Cast"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\QuestCast" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
SectionEnd
Section "Uninstall"
  Delete "$SMPROGRAMS\Quest Cast.lnk"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\QuestCast"
  !include "stage/uninstall.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
