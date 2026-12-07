# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""打包成单文件 exe（PyInstaller）。

用法（在仓库根目录）：
    python packaging/build_exe.py

产物：dist/Cf助手.exe

说明：
  * 用 --onefile 单文件；解包到临时目录运行，assets 已随包带进去。
  * 关掉 UPX 压缩（--noupx）：压缩过的二进制更容易被杀软启发式误报。
  * 带版本信息与图标，属性里能看到"Cf 助手 3.1"。
  * 日志写到 %LOCALAPPDATA%\\CfAssistant\\cf_app_log.txt（见 main.py 的 frozen 分支）。
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP_DIR = os.path.join(ROOT, "ck_assistant_v3.0")
DIST = os.path.join(ROOT, "dist")
BUILD = os.path.join(ROOT, "build")
EXE_NAME = "CfAssistant"
FINAL_NAME = "Cf助手.exe"

VERSION_TEMPLATE = """# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(3, 1, 0, 0),
    prodvers=(3, 1, 0, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          '080404B0',
          [StringStruct('CompanyName', 'Wei Qiguang'),
           StringStruct('FileDescription', 'Cf 助手 - 聊天军师'),
           StringStruct('FileVersion', '3.1.0.0'),
           StringStruct('InternalName', 'CfAssistant'),
           StringStruct('LegalCopyright', 'Copyright (c) 2026 Wei Qiguang, GPL-3.0'),
           StringStruct('OriginalFilename', 'Cf助手.exe'),
           StringStruct('ProductName', 'Cf 助手'),
           StringStruct('ProductVersion', '3.1.0.0')])
      ]
    ),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
"""


def make_icon():
    """把 PNG 转成多尺寸 ico（没有 ico 就用默认图标）。"""
    from PIL import Image

    src = os.path.join(APP_DIR, "assets", "app-icon.png")
    dst = os.path.join(HERE, "app.ico")
    if not os.path.exists(src):
        return None
    img = Image.open(src).convert("RGBA")
    img.save(dst, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return dst


def main():
    icon = make_icon()
    ver = os.path.join(HERE, "version_info.txt")
    with open(ver, "w", encoding="utf-8") as f:
        f.write(VERSION_TEMPLATE)

    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--noupx",
        "--name",
        EXE_NAME,
        "--distpath",
        DIST,
        "--workpath",
        BUILD,
        "--specpath",
        HERE,
        "--version-file",
        ver,
        "--add-data",
        os.path.join(APP_DIR, "assets") + os.pathsep + "assets",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "matplotlib",
        "--exclude-module",
        "numpy",
        "--exclude-module",
        "pandas",
        "--exclude-module",
        "scipy",
        "--exclude-module",
        "PyQt5.QtWebEngineWidgets",
        "--exclude-module",
        "PyQt5.QtWebEngineCore",
        "--exclude-module",
        "PyQt5.Qt3DCore",
        "--exclude-module",
        "PyQt5.QtMultimedia",
        "--exclude-module",
        "pytest",
    ]
    if icon:
        args += ["--icon", icon]
    args.append(os.path.join(APP_DIR, "main.py"))

    print("running pyinstaller ...")
    code = subprocess.call(args, cwd=APP_DIR)
    if code != 0:
        print("build failed, exit code", code)
        return code

    built = os.path.join(DIST, EXE_NAME + ".exe")
    final = os.path.join(DIST, FINAL_NAME)
    if os.path.exists(built):
        shutil.move(built, final)
    size = os.path.getsize(final) / 1024 / 1024 if os.path.exists(final) else 0
    print("exe:", final)
    print("size MB: %.1f" % size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
