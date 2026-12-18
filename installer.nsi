; Alfred Installer - NSIS Script
; Compile with: makensis installer.nsi

!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "WinCore.nsh"
!include "x64.nsh"

; ===== Configuration =====
!define APP_NAME "Alfred"
!define APP_VERSION "0.1.0"
!define APP_PUBLISHER "Emiliano"
!define APP_URL "https://github.com/alfred-ai/alfred"
!define APP_EXE "Alfred.exe"
!define INSTALL_DIR_REG_KEY "Software\Alfred"
!define INSTALL_DIR_REG_VALUE "InstallPath"

; Metadata
Name "${APP_NAME} ${APP_VERSION}"
OutFile "Alfred_Setup_${APP_VERSION}.exe"
InstallDir "$LOCALAPPDATA\Alfred"
InstallDirRegKey HKCU "${INSTALL_DIR_REG_KEY}" "${INSTALL_DIR_REG_VALUE}"
RequestExecutionLevel user
ShowInstDetails show

; Unicode support
Unicode true

; Compression
SetCompressor /SOLID lzma
SetCompressorDictSize 32

; Icon
!define MUI_ICON "assets\alfred-icon.ico"
!define MUI_UNICON "assets\alfred-icon.ico"

; ===== Pages =====
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

; Language
!insertmacro MUI_LANGUAGE "Spanish"

; ===== Variables =====
Var StartMenuFolder
Var CreateDesktopShortcut
Var CreateQuickLaunchShortcut
Var AutoStartAlfred

; ===== Functions =====
Function .onInit
    ; Check if running as admin (we don't need it for user install)
    UserInfo::GetAccountType
    Pop $0
    StrCmp $0 "Admin" 0 NotAdmin
    MessageBox MB_ICONWARNING "Se recomienda instalar sin permisos de administrador.$\n$\nEl instalador se ejecutará en modo usuario."
    NotAdmin:
    
    ; Check for existing installation
    ReadRegStr $0 HKCU "${INSTALL_DIR_REG_KEY}" "${INSTALL_DIR_REG_VALUE}"
    StrCmp $0 "" NoExistingInstall
    MessageBox MB_YESNO "Se detectó una instalación previa de Alfred en:$$\n$0$${NL}$${NL}¿Deseas actualizarla?" IDYES NoExistingInstall
    Abort
    NoExistingInstall:
FunctionEnd

Function onDirectoryChange
    ; Validate install directory
    ${GetParameters} $0
    StrCmp $0 "" DirOK
    MessageBox MB_ICONERROR "Ruta de instalación inválida."
    Abort
    DirOK:
FunctionEnd

; ===== Sections =====
Section "MainFiles" SEC_MAIN
    SetOutPath "$INSTDIR"
    
    ; Copy backend
    File /r "backend\src\alfred\*.py"
    File /r "backend\src\alfred\**\*.py"
    File "backend\pyproject.toml"
    File "backend\uv.lock"
    
    ; Copy frontend build
    File /r "frontend\dist\*.*"
    File /r "frontend\dist\**\*.*"
    
    ; Copy assets
    File /r "assets\*.*"
    
    ; Copy config files
    File ".env.example"
    File "README.md"
    File "LICENSE"
    
    ; Copy scripts
    File /r "scripts\*.py"
    
    ; Create start script
    File "Start Alfred.cmd"
    
    ; Write uninstall info
    WriteRegStr HKCU "${INSTALL_DIR_REG_KEY}" "${INSTALL_DIR_REG_VALUE}" "$INSTDIR"
    WriteRegStr HKCU "${INSTALL_DIR_REG_KEY}" "Version" "${APP_VERSION}"
    WriteRegStr HKCU "${INSTALL_DIR_REG_KEY}" "InstallDate" "$(GetDate)"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    
    ; Create .env from example if not exists
    IfFileExists "$INSTDIR\.env" SkipEnvCreate
    CopyFiles "$INSTDIR\.env.example" "$INSTDIR\.env"
    SkipEnvCreate:
SectionEnd

Section "DesktopShortcut" SEC_DESKTOP
    CreateDirectory "$SMPROGRAMS\Alfred"
    CreateShortcut "$DESKTOP\Alfred.lnk" "$INSTDIR\Start Alfred.cmd" "" "$INSTDIR\assets\alfred-icon.ico" 0
    CreateShortcut "$SMPROGRAMS\Alfred\Alfred.lnk" "$INSTDIR\Start Alfred.cmd" "" "$INSTDIR\assets\alfred-icon.ico" 0
    CreateShortcut "$SMPROGRAMS\Alfred\Desinstalar Alfred.lnk" "$INSTDIR\Uninstall.exe" "" "$INSTDIR\assets\alfred-icon.ico" 0
SectionEnd

Section "AutoStart" SEC_AUTOSTART
    ; Add to Windows startup (optional)
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "Alfred" '"$INSTDIR\Start Alfred.cmd" --minimized'
SectionEnd

Section "PythonDeps" SEC_PYTHON
    ; Check if Python is installed
    ReadRegStr $0 HKLM "Software\Python\PythonCore\3.11\InstallPath" ""
    StrCmp $0 "" NoPython311
    Goto PythonFound
    NoPython311:
    ReadRegStr $0 HKLM "Software\Python\PythonCore\3.12\InstallPath" ""
    StrCmp $0 "" NoPython312
    Goto PythonFound
    NoPython312:
    ReadRegStr $0 HKLM "Software\Python\PythonCore\3.13\InstallPath" ""
    StrCmp $0 "" NoPythonFound
    PythonFound:
    Goto PythonOK
    NoPythonFound:
    MessageBox MB_ICONWARNING "Python 3.11+ no encontrado.$\n$\nPor favor instala Python desde https://python.org$\nEl instalador continuará pero Alfred no funcionará sin Python."
    Goto PythonOK
    PythonOK:
    
    ; Check if uv is installed
    nsExec::ExecToLog 'uv --version'
    Pop $0
    StrCmp $0 "0" UVFound
    MessageBox MB_ICONWARNING "uv (gestor de paquetes Python) no encontrado.$\n$\nSe instalará automáticamente al ejecutar Alfred por primera vez."
    UVFound:
SectionEnd

; ===== Uninstall Section =====
Section "Uninstall"
    ; Remove registry entries
    DeleteRegKey HKCU "${INSTALL_DIR_REG_KEY}"
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "Alfred"
    
    ; Remove files
    RMDir /r "$INSTDIR"
    
    ; Remove shortcuts
    Delete "$DESKTOP\Alfred.lnk"
    Delete "$SMPROGRAMS\Alfred\Alfred.lnk"
    Delete "$SMPROGRAMS\Alfred\Desinstalar Alfred.lnk"
    RMDir "$SMPROGRAMS\Alfred"
    
    ; Uninstall Python packages (optional)
    ; nsExec::ExecToLog 'uv pip uninstall alfred'
SectionEnd

; ===== UI Customization =====
!define MUI_WELCOME_FINISH_TITLE "Alfred - Asistente de Voz IA"
!define MUI_WELCOME_FINISH_TITLE_3LINES
!define MUI_WELCOME_FINISH_TEXT "Alfred es tu asistente de voz personal con IA.$\n$\nOrbe neural plateado/perlado, wake word offline, STT local, TTS neural, integración Telegram y control de PC por voz."
!define MUI_FINISHPAGE_RUN "Alfred"
!define MUI_FINISHPAGE_RUN_FUNCTION RunAlfred
!define MUI_FINISHPAGE_SHOWREADME "README.md"
!define MUI_FINISHPAGE_LINK "Visitar GitHub"
!define MUI_FINISHPAGE_LINK_LOCATION "https://github.com/alfred-ai/alfred"

Function RunAlfred
    Exec '"$INSTDIR\Start Alfred.cmd"'
FunctionEnd

; ===== Custom Pages =====
; Custom page for options
!define MUI_CUSTOMFUNCTION_GUIINIT CustomOptionsPage

Function CustomOptionsPage
    ; Create checkboxes for optional components
    ${NSD_CreateCheckbox} 0 0 100% 12u "Crear acceso directo en el escritorio"
    Pop $CreateDesktopShortcut
    ${NSD_Check} $CreateDesktopShortcut
    
    ${NSD_CreateCheckbox} 0 15u 100% 12u "Iniciar Alfred al encender Windows"
    Pop $AutoStartAlfred
    ${NSD_Check} $AutoStartAlfred
FunctionEnd

; ===== Functions for installer logic =====
Function WriteUninstallReg
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "DisplayName" "Alfred ${APP_VERSION}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "Publisher" "${APP_PUBLISHER}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "URLInfoAbout" "${APP_URL}"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "InstallLocation" "$INSTDIR"
    WriteRegDWord HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "NoModify" 1
    WriteRegDWord HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "NoRepair" 1
    ${GetTime} "" "L" $0 $1 $2
    System::Call 'kernel32::GetLocalTime(sr0)'
    ${GetTime} "" "L" $0 $1 $2
    ; InstallDate in YYYYMMDD format
    System::Call 'kernel32::GetLocalTime(sr0)'
    Pop $0
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Alfred" "InstallDate" "$0"
FunctionEnd

Function GetDate
    System::Call 'kernel32::GetLocalTime(sr0)'
    Pop $0
    Exch $0
    ; Format as YYYY-MM-DD
    Push $0
    Push $1
    Push $2
    ; Year
    System::Call 'kernel32::GetLocalTime(sr0)'
    Pop $0
    ; This is simplified - in practice you'd parse the SYSTEMTIME structure
    StrCpy $0 "2024-12-18"
FunctionEnd

; ===== Section descriptions =====
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
    !insertmacro MUI_DESCRIPTION_TEXT ${SEC_MAIN} "Archivos principales de Alfred (backend, frontend, assets, scripts)"
    !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} "Crea accesos directos en el escritorio y menú Inicio"
    !insertmacro MUI_DESCRIPTION_TEXT ${SEC_AUTOSTART} "Inicia Alfred automáticamente al encender Windows"
    !insertmacro MUI_DESCRIPTION_TEXT ${SEC_PYTHON} "Verifica Python y uv (gestor de paquetes)"
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; ===== Language strings =====
LangString DESC_SecMain ${LANG_SPANISH} "Archivos principales de Alfred (backend, frontend, assets, scripts)"
LangString DESC_SecDesktop ${LANG_SPANISH} "Crea accesos directos en el escritorio y menú Inicio"
LangString DESC_SecAutoStart ${LANG_SPANISH} "Inicia Alfred automáticamente al encender Windows"
LangString DESC_SecPython ${LANG_SPANISH} "Verifica Python y uv (gestor de paquetes)"