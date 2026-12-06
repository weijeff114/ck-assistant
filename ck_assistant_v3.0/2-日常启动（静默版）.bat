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
echo 程序没能启动，下面是不带静默模式的输出，能看到真正的报错：
echo ------------------------------------------------------------
python launcher.py
echo ------------------------------------------------------------
echo.
echo 如果上面写着缺依赖，先双击 1-首次启动（检查环境）.bat。
echo 其它情况把这一段截图发给我。
pause
exit /b 1
