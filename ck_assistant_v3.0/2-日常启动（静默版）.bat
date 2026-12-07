@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
setlocal enabledelayedexpansion

del /q ".cf_started" >nul 2>nul

start "" pythonw launcher.py

set /a n=0
:waitmark
timeout /t 1 /nobreak >nul
if exist ".cf_started" exit /b 0
set /a n+=1
if !n! lss 25 goto waitmark

echo.
echo 窗口 25 秒内没有出现。
echo.
echo 请双击 1-启动（自动检查环境）.bat，它会显示完整报错。
echo.
echo ---- 最近一次启动日志（cf_app_log.txt 末尾 20 行）----
if exist cf_app_log.txt (
    powershell -NoProfile -Command "Get-Content cf_app_log.txt -Tail 20"
) else (
    echo   （没有 cf_app_log.txt）
)
echo ------------------------------------------------------
pause
exit /b 1
