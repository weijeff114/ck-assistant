@echo off
chcp 65001 >nul
title Cf 助手 v3.1 - 首次运行配置
color 0B
cd /d "%~dp0"

echo ====================================
echo   Cf 助手 v3.1 - 首次运行环境检查
echo ====================================
echo.

echo [1/3] 正在检查 Python 环境...
python --version >nul 2>nul
if %errorlevel% neq 0 (
    echo.
    echo [错误] 未检测到 Python！
    echo 请先前往 https://www.python.org/downloads/ 下载并安装。
    echo 安装时务必勾选 "Add Python to PATH" ！
    echo.
    pause
    exit /b 1
)
echo Python 环境正常。
echo.

echo [2/3] 正在安装依赖（首次运行可能需要1-2分钟，请耐心等待）...
echo 依赖清单见 requirements.txt，装完会显示 Successfully installed。
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if %errorlevel% neq 0 (
    echo.
    echo [提示] 清华镜像失败，改用官方源重试一次...
    python -m pip install -r requirements.txt
)
if %errorlevel% neq 0 (
    echo.
    echo [错误] 依赖没装上，先别启动 —— 否则只会看到一堆 ImportError。
    echo 常见原因：没联网 / pip 太旧 / 公司代理拦了 pypi。
    echo 手动重试：python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    echo.
    pause
    exit /b 1
)
echo.
echo [3/3] 依赖就绪，正在启动 Cf 助手 v3.1...
echo 如果弹出悬浮窗，说明配置成功！
echo 注意：关闭此黑框或按 Ctrl+C，程序就会退出。
echo.

python main.py

echo.
echo Cf 助手已退出。
echo 如果本次运行正常，以后请双击 2-日常启动（静默版）.bat 启动！
pause
