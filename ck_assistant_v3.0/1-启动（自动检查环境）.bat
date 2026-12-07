@echo off
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
title Cf 助手 v3.1 - 启动

echo ================================================
echo    Cf 助手 v3.1 - 启动（自动检查环境）
echo ================================================
echo   目录：%CD%
echo.

where python >nul 2>nul
if errorlevel 1 goto nopython

echo [1/2] Python 环境
python -c "import sys; print('  版本:', sys.version.split()[0]); print('  位置:', sys.executable)"
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"
if errorlevel 1 goto oldpython

echo.
echo [2/2] 依赖
python -c "import PyQt5, openai, httpx, bs4, duckduckgo_search, pyperclip, keyboard, PIL, fastapi, uvicorn" >nul 2>nul
if not errorlevel 1 goto depsok

echo   发现缺少依赖，开始安装（第一次要几分钟，别关窗口）
python -m pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple >nul 2>nul
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo.
    echo   清华镜像没成功，换官方源再试一次...
    python -m pip install -r requirements.txt
)
python -c "import PyQt5, openai, httpx, bs4, duckduckgo_search, pyperclip, keyboard, PIL, fastapi, uvicorn" >nul 2>nul
if errorlevel 1 goto pipfail
goto depsok

:depsok
echo   依赖齐全

echo.
echo 正在启动窗口：这个窗口要一直开着，关掉它程序就退出。
echo 不想看这个窗口，日常请用 2-日常启动（静默版）.bat。
echo.
python launcher.py
set "rc=%errorlevel%"
if not "%rc%"=="0" goto failed

echo.
echo 程序已正常退出。
echo 如果这不是你点的关闭，把上面内容截图发我。
pause
exit /b 0

:failed
echo.
echo ---- 启动失败。cf_app_log.txt 末尾 30 行：----
if exist cf_app_log.txt (
    powershell -NoProfile -Command "Get-Content cf_app_log.txt -Tail 30"
) else (
    echo   （没有 cf_app_log.txt，说明程序还没真正跑起来）
)
echo --------------------------------------------
echo 把上面这一整段截图发给我即可。
pause
exit /b 1

:nopython
echo [错误] 没找到 python 命令。
echo.
echo   1. 去 https://www.python.org/downloads/ 下载 Python 3.10 或更高版本
echo   2. 安装时务必勾选 Add python.exe to PATH
echo   3. 装完重开命令提示符，再双击本脚本
echo.
pause
exit /b 1

:oldpython
echo [错误] Python 版本低于 3.9，请装新版后重试。
echo.
pause
exit /b 1

:pipfail
echo [错误] 依赖没装全，启动会失败。常见原因：
echo   1. 网络问题（挂代理或换手机热点再试）
echo   2. Python 版本太新或太旧
echo 把上面的红字截图发我。
echo.
pause
exit /b 1
