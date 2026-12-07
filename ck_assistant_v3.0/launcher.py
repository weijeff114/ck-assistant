# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""启动器：先把错误兜住，再导入 main。

为什么需要它：`pythonw` 没有控制台，只要 import 阶段出一点错（缺模块、
Python 版本不对、某个库加载失败），进程会瞬间消失——用户看到的就是
「双击之后什么都没发生」。这个文件保证任何启动失败都留下痕迹：
  - 写进 cf_app_log.txt
  - 有控制台就打印并等你按回车
  - 没有控制台就弹一个 Windows 消息框
"""

import datetime
import os
import sys
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "cf_app_log.txt")
MIN_PY = (3, 9)


def _note(text):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("[launcher %s] %s\n" % (
                datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text))
    except Exception:
        pass


def _fail(title, detail):
    _note(title + "\n" + detail)
    message = title + "\n\n" + detail
    if getattr(sys, "stderr", None) is not None:
        try:
            print(message)
            input("\n按回车键退出…")
        except Exception:
            pass
        return
    # 无控制台（pythonw）：弹窗，否则用户什么都看不到
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message[:1500], "Cf 助手 · 启动失败", 0x10)
    except Exception:
        pass


def run():
    os.chdir(BASE)
    sys.path.insert(0, BASE)
    try:
        os.remove(os.path.join(BASE, ".cf_started"))
    except OSError:
        pass

    if sys.version_info < MIN_PY:
        _fail(
            "Python 版本太旧",
            "当前版本：%s\n需要 3.9 或更高。\n\n"
            "请到 https://www.python.org/downloads/ 安装 3.10+，"
            "安装时勾选 “Add python.exe to PATH”。" % sys.version.split()[0],
        )
        return 2

    try:
        import main  # noqa: F401  导入即完成启动（main.py 在模块级显示窗口）
    except ModuleNotFoundError as exc:
        missing = getattr(exc, "name", "") or ""
        if missing in ("PyQt5", "openai", "httpx", "bs4", "duckduckgo_search",
                       "pyperclip", "keyboard", "PIL", "fastapi", "uvicorn"):
            hint = ("缺少依赖：%s\n\n请先双击「1-启动（自动检查环境）.bat」安装依赖。"
                    % missing)
        else:
            hint = "缺少模块：%s\n\n请先双击「1-启动（自动检查环境）.bat」安装依赖。" % missing
        _fail("启动失败：缺少依赖", hint + "\n\n完整错误：\n" + traceback.format_exc())
        return 1
    except Exception:
        _fail("启动失败", traceback.format_exc())
        return 1

    _note("程序已退出")
    return 0


if __name__ == "__main__":
    sys.exit(run())
