@echo off
setlocal
rem Install (or update) the Fusion add-in for the current user.
rem These are persistent user folders, never webdeploy\production\<build>.
rem Prefer the current Autodesk Fusion folder; retain older installations.
set "API_DIR=%APPDATA%\Autodesk\Autodesk Fusion\API"
if not exist "%API_DIR%" if exist "%APPDATA%\Autodesk\Autodesk Fusion 360\API" set "API_DIR=%APPDATA%\Autodesk\Autodesk Fusion 360\API"
set "DEST=%API_DIR%\AddIns\SpaceMouseWASD"
xcopy /e /i /y "%~dp0addin\SpaceMouseWASD" "%DEST%" >nul
if errorlevel 1 (
    echo Install failed - check the source files and folder permissions.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
) else (
    echo Add-in installed to:
    echo   "%DEST%"
    echo.
    echo This user folder survives Fusion updates. No reinstall is needed
    echo unless you are updating SpaceMouse WASD itself.
    echo If Fusion uses a custom Add-Ins folder, add the folder above once
    echo through Scripts and Add-Ins, and enable Run on Startup.
    echo.
    echo Restart Fusion ^(or Shift+S ^> Add-Ins ^> SpaceMouseWASD ^> Run^).
)
if /i not "%~1"=="--no-pause" pause
exit /b 0
