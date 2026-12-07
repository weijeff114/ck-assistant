"""重新生成 docs/ 里的界面截图。

用法（仓库根目录）：
    python tests\\screenshots.py

不弹窗：用 Qt 的 WA_DontShowOnScreen 让窗口完成布局但不显示在屏幕上，
再 grab() 成 PNG。注意不能用 QT_QPA_PLATFORM=offscreen，那样渲染不出文字。
"""

import os
import sys

# 和 main.py 保持一致：界面默认放大 1.35 倍（改这里记得同步）
os.environ.setdefault("QT_SCALE_FACTOR", "1.35")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP = os.path.join(ROOT, "ck_assistant_v3.0")
DOCS = os.path.join(APP, "docs")

if not os.path.isdir(APP):
    raise SystemExit("找不到 %s，请在仓库根目录运行" % APP)

os.makedirs(DOCS, exist_ok=True)
os.chdir(APP)
sys.path.insert(0, APP)
os.environ.setdefault("QT_QPA_PLATFORM", "windows")

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

import ui
from ui_settings import SettingsDialog

app = QApplication([])


def paint(widget, name, size=None):
    widget.setAttribute(Qt.WA_DontShowOnScreen, True)
    if size:
        widget.resize(*size)
    widget.show()
    app.processEvents()
    app.processEvents()
    path = os.path.join(DOCS, name)
    ok = widget.grab().save(path, "PNG")
    print("[%s] %s" % ("OK" if ok else "FAIL", name))
    return widget


DEMO = {
    "surface_answer": "她像是在等你主动约",
    "surface_probs": {"随口一说": 25, "试探": 55, "真想约": 20},
    "deep_intents": {"想看你的态度": 62, "随口一说": 23, "真想约": 15},
    "affinity_score": 72,
    "danger_level": 3,
    "best_action": "接话约时间",
    "action_advice": "别问“你想去哪”，直接给两个选项，她只需要点头。",
    "persona_analysis": {"她": "嘴上说随便，其实心里有答案"},
    "replies": [
        {"style": "稳妥型",
         "text": "行啊，周六下午？我看了家新开的店，你要是不挑就走这个。",
         "prediction": "她会说“可以”，然后开始问几点"},
        {"style": "幽默型",
         "text": "可以，但我得先确认一下：你是真想出来，还是想看我被拒的样子。",
         "prediction": "她大概率回你一个“滚”，但会接着聊"},
        {"style": "冒犯型",
         "text": "那就这么定了，别到时候又说没空。",
         "prediction": "可能冷场，别在关系不稳时用"},
    ],
}


def states_sheet():
    """把 assets 里的表情拼成一张对照图，存 docs/mascot-states.png。"""
    from PIL import Image, ImageDraw, ImageFont

    items = [
        ("mascot-anime.png", "平常", "默认"),
        ("mascot-greet.png", "打招呼", "刚启动"),
        ("mascot-think.png", "思考中", "分析中"),
        ("mascot-happy.png", "高兴", "完成"),
        ("mascot-smug.png", "得意", "好感高"),
        ("mascot-worried.png", "担心", "危险高"),
        ("mascot-sorry.png", "抱歉", "出错"),
        ("mascot-wink.png", "已复制", "复制成功"),
    ]
    bg = (15, 18, 24)
    card = (22, 26, 34)
    text = (230, 233, 239)
    muted = (138, 146, 163)
    font = r"C:\Windows\Fonts\msyh.ttc"
    f_title = ImageFont.truetype(font, 24)
    f_name = ImageFont.truetype(font, 16)
    f_desc = ImageFont.truetype(font, 12)
    cols = 4
    cell = 190
    pad = 20
    rows = (len(items) + cols - 1) // cols
    W = cols * cell + pad * 2
    H = 70 + rows * (cell + 46) + pad
    canvas = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(canvas)
    d.text((pad, 22), "吉祥物表情", font=f_title, fill=text)
    for i, (name, label, desc) in enumerate(items):
        col = i % cols
        row = i // cols
        x = pad + col * cell
        y = 66 + row * (cell + 46)
        d.rounded_rectangle([x + 5, y, x + cell - 5, y + cell - 5], radius=12, fill=card)
        src = os.path.join(APP, "assets", name)
        if not os.path.exists(src):
            continue
        img = Image.open(src).convert("RGBA").resize((160, 160), Image.LANCZOS)
        canvas.paste(img, (x + 10, y + 5), img)
        d.text((x + 10, y + cell - 2), label, font=f_name, fill=text)
        d.text((x + 10, y + cell + 18), desc, font=f_desc, fill=muted)
    out = os.path.join(DOCS, "mascot-states.png")
    canvas.save(out)
    print("[OK] mascot-states.png")


def main():
    window = paint(ui.CfWindow(), "main-window.png", (600, 940))

    # 三个表情状态
    for state, name in (("think", "state-think.png"), ("sorry", "state-sorry.png")):
        window.set_mascot(state)
        app.processEvents()
        app.processEvents()
        ok = window.grab().save(os.path.join(DOCS, name), "PNG")
        print("[%s] %s" % ("OK" if ok else "FAIL", name))
    window.set_mascot("idle")
    app.processEvents()

    window.update_data(DEMO)
    app.processEvents()
    app.processEvents()
    print("[%s] main-window-result.png"
          % ("OK" if window.grab().save(os.path.join(DOCS, "main-window-result.png"), "PNG") else "FAIL"))

    # 底部浮层提示
    window.show_toast("分析完成 · 已存进历史", "happy", 60000)
    app.processEvents()
    app.processEvents()
    print("[%s] state-toast.png"
          % ("OK" if window.grab().save(os.path.join(DOCS, "state-toast.png"), "PNG") else "FAIL"))

    try:
        window.toggle_history()
        app.processEvents()
        paint(window, "history-panel.png")
        window.toggle_history()
    except Exception as exc:
        print("[FAIL] history-panel.png", exc)
    paint(ui.LorebookManagerDialog(window), "lorebook-dialog.png", (540, 600))
    # 用量页：用临时统计文件灌几条演示数据，不污染真实 ~/.cf_assistant/usage.json
    _usage_orig = None
    try:
        import tempfile

        import usage as _usage

        _usage_orig = _usage.USAGE_FILE
        _usage.USAGE_FILE = os.path.join(tempfile.mkdtemp(prefix="cf_shot_"), "usage.json")
        for _p, _c, _m, _ss in [
            (1820, 310, "deepseek-chat", "默认单聊"),
            (2410, 402, "deepseek-chat", "默认单聊"),
            (3050, 512, "deepseek-chat", "同学 A"),
            (1500, 280, "deepseek-chat", "默认单聊"),
            (4180, 690, "deepseek-chat", "同学 A"),
            (2260, 355, "deepseek-chat", "家里"),
        ]:
            _usage.record(_p, _c, _m, _ss)
    except Exception as exc:
        print("[warn] 用量演示数据失败", exc)

    dlg_settings = SettingsDialog(window)
    paint(dlg_settings, "settings-dialog.png", (750, 850))
    dlg_settings.tabs.setCurrentIndex(2)
    app.processEvents()
    paint(dlg_settings, "settings-appearance.png", (750, 850))
    dlg_settings.tabs.setCurrentIndex(3)
    app.processEvents()
    paint(dlg_settings, "settings-advanced.png", (750, 850))
    dlg_settings.tabs.setCurrentIndex(5)
    app.processEvents()
    paint(dlg_settings, "usage-panel.png", (750, 850))
    try:
        if _usage_orig:
            _usage.USAGE_FILE = _usage_orig
    except Exception:
        pass
    try:
        states_sheet()
    except Exception as exc:
        print("[FAIL] mascot-states.png", exc)
    print("DONE")


if __name__ == "__main__":
    main()
