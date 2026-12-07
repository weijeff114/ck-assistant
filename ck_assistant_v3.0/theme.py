"""配色令牌 + 全局样式表 + 位图缩放工具。"""

from PyQt5.QtCore import Qt


def hi_dpi_pixmap(widget, pix, w, h=None, mode=None):
    """按设备像素比缩放位图，避免高 DPI（QT_SCALE_FACTOR）下被二次放大糊掉。"""
    if mode is None:
        mode = Qt.KeepAspectRatio
    h = w if h is None else h
    try:
        dpr = float(widget.devicePixelRatioF()) or 1.0
    except Exception:
        dpr = 1.0
    if dpr <= 1.0:
        return pix.scaled(w, h, mode, Qt.SmoothTransformation)
    out = pix.scaled(int(round(w * dpr)), int(round(h * dpr)), mode, Qt.SmoothTransformation)
    out.setDevicePixelRatio(dpr)
    return out


# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""界面主题：颜色与全局样式表。

所有控件只认这里的令牌，不再各写各的荧光色。改配色改这一个文件就行。
"""

import os

_THEME_DIR = os.path.dirname(os.path.abspath(__file__))
_CHEVRON = os.path.join(_THEME_DIR, "assets", "chevron.png").replace("\\", "/")

COLORS = {
    "window": "#0F1218",
    "surface": "#161A22",
    "surface_alt": "#1B2029",
    "border": "#262C38",
    "border_strong": "#3A4252",
    "text": "#E6E9EF",
    "text_dim": "#C9D1E0",
    "muted": "#8A92A3",
    "faint": "#5A6272",
    "accent": "#5B8CFF",
    "accent_hover": "#6E9BFF",
    "accent_press": "#4E7BE6",
    "success": "#37C98B",
    "warn": "#F5B83D",
    "danger": "#FF6B6B",
}

APP_QSS = """
* {
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", sans-serif;
    outline: none;
}
QWidget { color: #E6E9EF; font-size: 13px; }
QLabel { background: transparent; }

QDialog { background: #161A22; }
QToolTip { background: #1B2029; color: #E6E9EF; border: 1px solid #3A4252; padding: 6px 8px; border-radius: 6px; }

/* ---------- 按钮 ---------- */
QPushButton {
    background: transparent;
    border: 1px solid #2E3441;
    border-radius: 8px;
    padding: 6px 12px;
    color: #C9D1E0;
}
QPushButton:hover  { background: #232935; border-color: #3A4252; color: #FFFFFF; }
QPushButton:pressed { background: #1B2029; }
QPushButton:disabled { color: #5A6272; border-color: #232935; }

QPushButton#primary {
    background: #5B8CFF; border: none; border-radius: 10px;
    color: #0B1220; font-size: 15px; font-weight: 600; padding: 12px;
}
QPushButton#primary:hover   { background: #6E9BFF; }
QPushButton#primary:pressed { background: #4E7BE6; }
QPushButton#primary:disabled { background: #2C3547; color: #6B7488; }

QPushButton#chip { padding: 4px 10px; border-radius: 8px; font-size: 12px; }
QPushButton#ghost { border: none; color: #8A92A3; padding: 4px 8px; }
QPushButton#ghost:hover { color: #FFFFFF; background: #232935; border-radius: 6px; }

QPushButton#icon,
QPushButton#iconClose,
QPushButton#iconMin {
    border: none; background: transparent; color: #8A92A3;
    font-size: 14px; padding: 0; border-radius: 6px;
}
QPushButton#icon:hover      { background: #232935; color: #FFFFFF; }
QPushButton#iconMin:hover   { background: #232935; color: #FFFFFF; }
QPushButton#iconClose:hover { background: rgba(255, 107, 107, 0.18); color: #FF6B6B; }

QPushButton#danger { color: #FF6B6B; border-color: rgba(255, 107, 107, 0.35); }
QPushButton#danger:hover { background: rgba(255, 107, 107, 0.12); border-color: rgba(255, 107, 107, 0.55); }

QPushButton#reply, QLabel#reply {
    text-align: left; padding: 12px 14px; border-radius: 10px;
    background: #1B2029; border: 1px solid #2E3441; color: #D5DCEA;
    font-size: 13px;
}
QPushButton#reply:hover, QLabel#reply:hover { background: #212836; border-color: #3A4252; color: #FFFFFF; }
QPushButton#replyAccent, QLabel#replyAccent {
    text-align: left; padding: 12px 14px; border-radius: 10px;
    background: rgba(91, 140, 255, 0.10); border: 1px solid rgba(91, 140, 255, 0.35); color: #BFD2FF;
    font-size: 13px;
}
QPushButton#replyAccent:hover, QLabel#replyAccent:hover { background: rgba(91, 140, 255, 0.18); border-color: #5B8CFF; color: #FFFFFF; }

QPushButton#replyDanger, QLabel#replyDanger {
    text-align: left; padding: 12px 14px; border-radius: 10px;
    background: rgba(255, 107, 107, 0.08); border: 1px solid rgba(255, 107, 107, 0.30); color: #FFB3B3;
    font-size: 13px;
}
QPushButton#replyDanger:hover, QLabel#replyDanger:hover { background: rgba(255, 107, 107, 0.16); border-color: #FF6B6B; color: #FFFFFF; }

QPushButton#replyMad, QLabel#replyMad {
    text-align: left; padding: 12px 14px; border-radius: 10px;
    background: rgba(168, 120, 255, 0.08); border: 1px solid rgba(168, 120, 255, 0.28); color: #D7C2FF;
    font-size: 13px;
}
QPushButton#replyMad:hover, QLabel#replyMad:hover { background: rgba(168, 120, 255, 0.16); border-color: #A878FF; color: #FFFFFF; }

/* ---------- 输入类 ---------- */
QTextEdit, QPlainTextEdit, QLineEdit {
    background: #141821; border: 1px solid #262C38; border-radius: 10px;
    padding: 10px; color: #E6E9EF; font-size: 13px;
    selection-background-color: #33518C; selection-color: #FFFFFF;
}
QTextEdit:focus, QPlainTextEdit:focus, QLineEdit:focus {
    border-color: #4E7BE6; background: #161B25;
}

QComboBox {
    background: #1B2029; border: 1px solid #2E3441; border-radius: 8px;
    padding: 4px 26px 4px 10px; font-size: 12px; color: #D5DCEA;
}
QComboBox:hover { border-color: #3C4557; }
QComboBox:focus { border-color: #5B8CFF; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox::down-arrow {
    image: url("__CHEVRON__");
    width: 10px; height: 6px; margin-right: 8px;
}
QComboBox QAbstractItemView {
    background: #161A22; border: 1px solid #2E3441; padding: 4px;
    selection-background-color: #263041; selection-color: #FFFFFF;
}

QCheckBox { color: #C9D1E0; font-size: 12px; spacing: 6px; }
QCheckBox::indicator {
    width: 14px; height: 14px; border-radius: 4px;
    border: 1px solid #3A4252; background: #141821;
}
QCheckBox::indicator:checked { background: #5B8CFF; border-color: #5B8CFF; }

/* ---------- 菜单 ---------- */
QMenu { background: #171B23; border: 1px solid #2A3040; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 8px 18px; border-radius: 6px; color: #D5DCEA; }
QMenu::item:selected { background: #263041; color: #FFFFFF; }
QMenu::separator { height: 1px; background: #262C38; margin: 6px 8px; }

/* ---------- 列表 / 表格 ---------- */
QListWidget { background: transparent; border: none; }
QListWidget::item { padding: 10px; border-radius: 8px; color: #C9D1E0; }
QListWidget::item:hover { background: #1E242F; }
QListWidget::item:selected { background: #22304A; color: #FFFFFF; }

QListWidget#boxed {
    background: #141821; border: 1px solid #262C38; border-radius: 10px; padding: 4px;
}

QFrame#toast {
    background: #1F2531;
    border: 1px solid #2C3342;
    border-radius: 14px;
}
QLabel#toastText { color: #E6E9EF; font-size: 12px; }

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }

QScrollArea#resultScroll { background: transparent; border: none; }
QScrollArea#resultScroll > QWidget > QWidget { background: transparent; }

QTableWidget {
    background: #141821; alternate-background-color: #161B24;
    border: 1px solid #262C38; border-radius: 10px;
    gridline-color: #1E2430; selection-background-color: rgba(91, 140, 255, 0.16);
    selection-color: #E6E9EF; padding: 2px;
}
QTableWidget::item { padding: 4px 8px; }
QHeaderView { background: #141821; }
QHeaderView::section {
    background: #171B24; color: #8A92A3; border: none;
    border-bottom: 1px solid #262C38; padding: 6px 8px;
}
QTableCornerButton::section { background: #171B24; border: none; }
QHeaderView::section { background: #1B2029; color: #8A92A3; border: none; padding: 6px; }

/* ---------- 滚动条 ---------- */
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #333B4B; border-radius: 4px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #44506A; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px; }
QScrollBar::handle:horizontal { background: #333B4B; border-radius: 4px; min-width: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

/* ---------- 结构性容器 ---------- */
QFrame#panel { background: #161A22; border: 1px solid #262C38; border-radius: 16px; }
QFrame#divider { background: #242A36; border: none; max-height: 1px; min-height: 1px; }
QFrame#imagePreview { background: #141821; border: 1px dashed #3A4252; border-radius: 12px; }

/* ---------- 文字层级 ---------- */
QLabel#emptyTitle { font-size: 15px; font-weight: 600; color: #E6E9EF; }
QLabel#emptyTitle:disabled { color: #E6E9EF; }

QLabel#appTitle   { font-size: 15px; font-weight: 600; color: #FFFFFF; }
QLabel#panelTitle { font-size: 13px; font-weight: 600; color: #E6E9EF; }
QLabel#muted      { color: #8A92A3; font-size: 12px; }
QLabel#faint      { color: #5A6272; font-size: 11px; }
QLabel#card {
    background: #171B23; border: 1px solid #262C38; border-radius: 10px;
    padding: 10px; color: #D5DCEA; font-size: 12px;
}
QLabel#advice {
    background: rgba(91, 140, 255, 0.10); border: 1px solid rgba(91, 140, 255, 0.30);
    border-radius: 10px; padding: 10px; color: #BFD2FF; font-weight: 600; font-size: 13px;
}

/* ---------- 设置页 ---------- */
QTabWidget::pane { border: 1px solid #262C38; border-radius: 10px; background: #141821; }
QTabBar::tab {
    background: transparent; color: #8A92A3; padding: 8px 14px;
    border-bottom: 2px solid transparent;
}
QTabBar::tab:selected { color: #FFFFFF; border-bottom: 2px solid #5B8CFF; }
QSlider::groove:horizontal { height: 4px; background: #262C38; border-radius: 2px; }
QSlider::handle:horizontal {
    width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;
    background: #5B8CFF;
}
"""

APP_QSS = APP_QSS.replace("__CHEVRON__", _CHEVRON)
# 对话框里的标签比正文浅一档
APP_QSS += "\nQDialog QLabel { color: #8A92A3; }\nQDialog QCheckBox { color: #C9D1E0; }\n"

_FONT_SCALE = 1.0


def build_qss(font_scale=1.0):
    """按字号倍率生成样式表：只缩放 font-size，布局尺寸不动。"""
    try:
        fs = float(font_scale)
    except Exception:
        fs = 1.0
    fs = max(0.7, min(1.6, fs))
    import re as _re

    def _sub(m):
        return "font-size: %dpx" % max(9, int(round(int(m.group(1)) * fs)))

    return _re.sub(r"font-size:\s*(\d+)px", _sub, APP_QSS)


def set_font_scale(font_scale):
    """记住当前字号倍率（0.7–1.6），只影响后续新建的控件。"""
    global _FONT_SCALE
    try:
        _FONT_SCALE = max(0.7, min(1.6, float(font_scale)))
    except Exception:
        _FONT_SCALE = 1.0
    return _FONT_SCALE


def get_font_scale():
    return _FONT_SCALE


def qss():
    """当前字号倍率下的样式表。"""
    return build_qss(_FONT_SCALE)


def restyle_all():
    """把当前样式表重新贴到所有顶层窗口（改字号后即时生效）。"""
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return
    sheet = qss()
    for w in app.topLevelWidgets():
        try:
            w.setStyleSheet(sheet)
        except Exception:
            pass

