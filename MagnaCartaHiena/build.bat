@echo off
chcp 65001 >nul
title Magna Carta Hiena - Build Portable EXE

echo ============================================================
echo           MAGNA CARTA HIENA - Build Portable EXE
echo ============================================================
echo.

cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo Installing PyInstaller...
pip install pyinstaller -q

echo.
echo Building executable (this may take a few minutes)...
echo.

python build.py --all

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================
    echo                    BUILD SUCCESSFUL!
    echo ============================================================
    echo   Output: dist\MagnaCartaHiena_Portable\
    echo   Executable: dist\MagnaCartaHiena_Portable\MagnaCartaHiena.exe
    echo ============================================================
) else (
    echo.
    echo Build FAILED! Check the error messages above.
)

echo.
pause
