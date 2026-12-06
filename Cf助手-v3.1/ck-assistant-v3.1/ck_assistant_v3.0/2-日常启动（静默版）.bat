@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

rem 先删掉启动标记，等程序起来后会自己写一个
del /q ".cf_started" >nul 2>nul

start "" pythonw launcher.py
timeout /t 6 /nobreak >nul

if exist ".cf_started" exit /b 0

echo.
echo 程序没能启动，下面是不带静默模式的输出，能看到真正的报错：
echo ------------------------------------------------------------
python launcher.py
echo ------------------------------------------------------------
echo.
echo 如果上面能看到「缺少依赖」之类的字样，先双击 1-首次启动（检查环境）.bat。
echo 其它情况把这一段截图发给我。
pause
exit /b 1
