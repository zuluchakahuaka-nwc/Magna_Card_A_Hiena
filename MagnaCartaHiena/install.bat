@echo off
chcp 65001 >nul
title Magna Carta Hiena - Quick Install

echo ============================================================
echo           MAGNA CARTA HIENA - Quick Install
echo ============================================================
echo.

cd /d "%~dp0"

echo Installing dependencies globally...
echo.

pip install customtkinter psutil pywin32 WMI matplotlib reportlab jinja2 pyyaml Pillow

echo.
echo ============================================================
echo   Installation complete!
echo.
echo   To run the application:
echo     python main.py
echo.
echo   Or use run.bat (creates venv)
echo.
echo   To test disk detection:
echo     python test_disk_detection.py
echo ============================================================
echo.

pause
