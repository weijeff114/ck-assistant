@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

echo ================================================
echo    Cf 助手 v3.1 - 首次启动（检查环境）
echo ================================================
echo.

where python >nul 2>nul
if errorlevel 1 goto nopython

echo [1/3] Python 环境
python -c "import sys; print('  版本:', sys.version.split()[0]); print('  位置:', sys.executable)"
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"
if errorlevel 1 goto oldpython

echo.
echo [2/3] 安装依赖（第一次要几分钟，耐心等，不要关窗口）
python -m pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple >nul 2>nul
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo.
    echo 清华镜像没成功，换官方源再试一次...
    python -m pip install -r requirements.txt
)
if errorlevel 1 goto pipfail

echo.
echo [3/3] 检查关键依赖
python -c "import PyQt5, openai, httpx, bs4, duckduckgo_search, pyperclip, keyboard, PIL, fastapi, uvicorn; print('  依赖齐全')"
if errorlevel 1 goto depfail

echo.
echo 环境没问题，正在启动窗口...
echo 提示：这个黑窗口要一直开着，关掉它程序也会跟着退出。
echo.
python launcher.py
echo.
echo 程序已退出。如果上面有红色报错，截图发给我。
pause
exit /b 0

:nopython
echo [错误] 这个电脑上没找到 python 命令。
echo.
echo   1. 去 https://www.python.org/downloads/ 下载 Python 3.10 或更高版本
echo   2. 安装时务必勾选 "Add python.exe to PATH"
echo   3. 装完重启命令提示符，再双击本脚本
echo.
pause
exit /b 1

:oldpython
echo [错误] Python 版本太低，需要 3.9 以上。请装新版 Python 后重试。
echo.
pause
exit /b 1

:pipfail
echo [错误] 依赖安装失败。常见原因：
echo   1. 网络问题（挂代理，或换手机热点再试）
echo   2. Python 版本太新或太旧
echo 把上面的红字截图发给我，我帮你看看。
echo.
pause
exit /b 1

:depfail
echo [错误] 依赖没有装全，启动会失败。
echo 把上面的报错截图发给我。
echo.
pause
exit /b 1
