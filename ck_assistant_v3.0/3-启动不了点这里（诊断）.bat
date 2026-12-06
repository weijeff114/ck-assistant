@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

echo ================================================
echo    Cf 助手 v3.1 - 启动诊断
echo ================================================
echo.
echo 目录: %CD%
echo.
echo ---- 1. Python ----
where python
python -c "import sys, platform; print('版本:', sys.version); print('路径:', sys.executable); print('系统:', platform.platform())"
echo.
echo ---- 2. 依赖 ----
python -c "import importlib;names=['PyQt5','openai','httpx','bs4','duckduckgo_search','pyperclip','keyboard','PIL','fastapi','uvicorn'];[print('  %-18s' % n, getattr(importlib.import_module(n),'__version__','(无版本号)')) for n in names]"
echo.
echo ---- 3. 最近一次启动日志（cf_app_log.txt 末尾）----
if exist cf_app_log.txt (
    powershell -NoProfile -Command "Get-Content cf_app_log.txt -Tail 30"
) else (
    echo   （没有 cf_app_log.txt，说明程序还没跑起来过）
)
echo.
echo ---- 4. 直接启动（报错会显示在这里）----
python launcher.py
echo.
echo 上面所有内容截图发给我即可。
pause
