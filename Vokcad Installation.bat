@echo off
chcp 65001 >nul
setlocal EnableExtensions
title vokcad Installation
color 0A

echo ==================================================
echo   vokcad - Windows 10/11 installer
echo   Rust core + Python API + DXF examples
echo ==================================================
echo.
echo   Usage:
echo     "Vokcad Installation.bat"                 basic install
echo     "Vokcad Installation.bat" -Render         also write PNG previews
echo     "Vokcad Installation.bat" -SkipBuild      skip cargo build
echo     "Vokcad Installation.bat" -SkipTests      skip tests
echo.
echo   Log: install-vokcad.log (in this folder)
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install-vokcad.ps1" %*
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo [OK] vokcad is installed.  Log: %~dp0install-vokcad.log
) else (
    echo [FAILED] installer exit code %RC%.  See %~dp0install-vokcad.log
)
echo.
pause
exit /b %RC%
