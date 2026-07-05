@echo off
chcp 65001 >nul
title Magna Carta Hiena - Install & Run

REM Self-elevate to administrator
whoami /groups | findstr /c:"S-1-16-12288" >nul 2>&1
if %errorlevel% neq 0 (
    echo Requesting administrator privileges...
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

set LOGFILE=run_log.txt

echo ============================================================
echo            MAGNA CARTA HIENA - Flash Diagnostic
echo ============================================================
echo.

cd /d "%~dp0"

echo ============================================================ > %LOGFILE% 2>&1
echo Start time: %date% %time% >> %LOGFILE% 2>&1
echo Current directory: %cd% >> %LOGFILE% 2>&1

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv >> %LOGFILE% 2>&1
    if errorlevel 1 (
        echo ERROR: Failed to create venv! >> %LOGFILE% 2>&1
        echo ERROR: Failed to create virtual environment!
        pause
        exit /b 1
    )
)

echo Activating virtual environment...
call venv\Scripts\activate.bat >> %LOGFILE% 2>&1

echo Checking dependencies...
pip show customtkinter >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install customtkinter psutil pywin32 WMI matplotlib reportlab jinja2 pyyaml Pillow >> %LOGFILE% 2>&1
) else (
    echo Dependencies already installed.
)

echo.
echo ============================================================
echo Starting Magna Carta Hiena...
echo ============================================================
echo.
echo Starting application... >> %LOGFILE% 2>&1

python main.py >> %LOGFILE% 2>&1

if errorlevel 1 (
    echo.
    echo ERROR: Application failed!
    type %LOGFILE%
)

echo.
pause
