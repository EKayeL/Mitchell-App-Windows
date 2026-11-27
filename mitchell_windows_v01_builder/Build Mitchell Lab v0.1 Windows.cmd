@echo off
setlocal
cd /d "%~dp0"
echo Building Mitchell Lab Analysis for Windows x64...
echo This step downloads dependencies on the BUILD COMPUTER, not colleagues' machines.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0builder\build_windows.ps1"
if errorlevel 1 (
    echo.
    echo BUILD FAILED. See MitchellWindowsBuild.log in this folder.
) else (
    echo.
    echo BUILD COMPLETE. Open Release_v0.1 in this folder.
    start "" "%~dp0Release_v0.1"
)
echo.
pause
