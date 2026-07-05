@echo off
chcp 65001 >nul
title Magna Carta Hiena - Disk Detection Test

echo ============================================================
echo           MAGNA CARTA HIENA - Disk Detection Test
echo ============================================================
echo.

cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python test_disk_detection.py
pause
