@echo off
title Ledger Platform - Start
cd /d "%~dp0"

REM ---- Machine-specific overrides (local-env.bat is git-ignored) ----
if exist "%~dp0local-env.bat" call "%~dp0local-env.bat"

REM ---- Auto-resolve from current PATH + registry persistent PATH (any drive) ----
for /f "usebackq tokens=1,* delims==" %%A in (`powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0resolve-paths.ps1"`) do (
    if "%%A"=="PYTHON" if not defined PYTHON_EXE set "PYTHON_EXE=%%B"
    if "%%A"=="NPM" if not defined NPM_CMD set "NPM_CMD=%%B"
)
if not defined PYTHON_EXE set "PYTHON_EXE=python"
if not defined NPM_CMD set "NPM_CMD=npm.cmd"

echo ============================================
echo            Ledger Platform  START
echo ============================================
echo.

REM ---- 0. Check interpreters before opening any window ----
"%PYTHON_EXE%" --version >nul 2>&1
if errorlevel 1 goto no_python
call "%NPM_CMD%" --version >nul 2>&1
if errorlevel 1 goto no_npm
echo       Python: %PYTHON_EXE%
echo       npm   : %NPM_CMD%
goto checked

:no_python
echo [ERROR] Python not found: %PYTHON_EXE%
echo         Install Python 3.12 with "Add to PATH", or set PYTHON_EXE in local-env.bat
pause
exit /b 1

:no_npm
echo [ERROR] npm not found: %NPM_CMD%
echo         Check in a fresh terminal: where npm
echo         Fix: copy local-env.bat.example to local-env.bat, set NPM_CMD to full path
echo         e.g. set "NPM_CMD=C:\path\to\npm.cmd"
pause
exit /b 1

:checked

REM ---- 1. Start Django backend ----
echo [1/3] Starting Django backend (127.0.0.1:41771) ...
netstat -ano | findstr ":41771 " | findstr "LISTENING" >nul
if errorlevel 1 (
    start "Ledger-Backend" /D "%~dp0backend" cmd /s /k ""%PYTHON_EXE%" manage.py runserver 127.0.0.1:41771"
    echo       Backend window opened
) else (
    echo       Backend already running, skipped
)

REM ---- 2. Start Vite frontend ----
echo [2/3] Starting Vite frontend (127.0.0.1:41770) ...
netstat -ano | findstr ":41770 " | findstr "LISTENING" >nul
if errorlevel 1 (
    start "Ledger-Frontend" /D "%~dp0frontend" cmd /s /k "call "%NPM_CMD%" run dev"
    echo       Frontend window opened
) else (
    echo       Frontend already running, skipped
)

REM ---- 3. Wait until BOTH backend and frontend ready, then open browser ----
echo [3/3] Waiting for backend (41771) and frontend (41770) ...
set /a n=0
:waitloop
set /a backend_up=0
set /a frontend_up=0
netstat -ano | findstr ":41771 " | findstr "LISTENING" >nul
if not errorlevel 1 set /a backend_up=1
netstat -ano | findstr ":41770 " | findstr "LISTENING" >nul
if not errorlevel 1 set /a frontend_up=1
if "%backend_up%"=="1" if "%frontend_up%"=="1" goto ready
set /a n+=1
if %n% GEQ 60 (
    echo       Timeout after 60s. Backend=%backend_up% Frontend=%frontend_up%.
    echo       Check the backend window, then open http://127.0.0.1:41770 manually.
    goto done
)
timeout /t 1 /nobreak >nul
goto waitloop
:ready
echo       Ready. Opening browser ...
start "" http://127.0.0.1:41770
:done

echo.
echo Done. Backend and frontend are running in separate windows.
echo To stop, double-click stop-platform.bat in the same folder.
echo.
pause
