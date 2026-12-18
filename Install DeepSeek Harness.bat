@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Install DeepSeek Harness
color 0B

echo ==================================================
echo   DeepSeek Harness - Windows x64 downloader
echo   Official feed: download.deepseek.com/dsh-desk
echo ==================================================
echo.
echo   Usage:
echo     "Install DeepSeek Harness.bat"            download + verify (this PC's platform)
echo     "Install DeepSeek Harness.bat" -Install   download, verify, run installer
echo     "Install DeepSeek Harness.bat" -DryRun    show version/url only
echo     "Install DeepSeek Harness.bat" -List      list the official feeds
echo     "Install DeepSeek Harness.bat" -Platform mac-arm64 -OutDir D:\transfers
echo     "Install DeepSeek Harness.bat" -Channel beta
echo.
echo   Log: deepseek-harness.log (in this folder)
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install-deepseek-harness.ps1" %*
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo [OK] finished - see the messages above.
) else (
    echo [FAILED] exit code %RC%.  See %~dp0deepseek-harness.log
)
echo.
pause
exit /b %RC%
