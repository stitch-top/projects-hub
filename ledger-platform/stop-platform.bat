@echo off
title Ledger Platform - Stop
cd /d "%~dp0"

echo ============================================
echo            Ledger Platform  STOP
echo ============================================
echo.

echo Stopping platform windows and processes ...
echo.

REM Close all related windows/processes by command line (title matching is unreliable
REM because Vite renames its console window), then fall back to port-based cleanup.
if not exist "%~dp0stop-platform.ps1" (
    echo [ERROR] stop-platform.ps1 not found in this folder.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop-platform.ps1"

REM Fallback: kill anything still listening on the platform ports.
for %%P in (41770 41771) do (
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%%P " ^| findstr "LISTENING"') do (
        echo    Stopping leftover port %%P process PID=%%a
        taskkill /PID %%a /F /T >nul 2>&1
    )
)

echo.
echo Frontend and backend stopped. MySQL service untouched.
echo.
pause
