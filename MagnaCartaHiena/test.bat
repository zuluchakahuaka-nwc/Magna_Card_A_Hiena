@echo off
chcp 65001 >nul
title Magna Carta Hiena - Run Tests

echo ╔════════════════════════════════════════════════════════════╗
echo ║           MAGNA CARTA HIENA - Run Tests                    ║
echo ╚════════════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo Running pytest...
echo.
pytest tests/ -v

echo.
pause
