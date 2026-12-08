"""配色令牌 + 全局样式表 + 位图缩放工具。"""

import re as _re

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

# ---------------------------------------------------------------- 主题
# 只换"表层色"：背景、面板、边框、文字、主色。
# 做法是拿当前深蓝主题的色值当模板，按表做整体替换，样式表本身不用重写。

_THEME_SEED = {
    "bg_top": "#181C25",
    "bg_bottom": "#101319",
    "panel0": "#141821",
    "panel": "#161A22",
    "panel2": "#1B2029",
    "panel3": "#232935",
    "border": "#262C38",
    "border2": "#2E3441",
    "border3": "#3A4252",
    "text": "#E6E9EF",
    "text2": "#D5DCEA",
    "text3": "#C9D1E0",
    "muted": "#8A92A3",
    "faint": "#5A6272",
    "accent": "#5B8CFF",
    "accent_dark": "#4E7BE6",
    "accent_light": "#6E9BFF",
    "accent_soft": "#BFD2FF",
}

THEMES = {
    "midnight": dict(_THEME_SEED, label="午夜蓝"),
    "graphite": dict(
        _THEME_SEED,
        label="石墨灰",
        bg_top="#1B1C1F", bg_bottom="#101113",
        panel0="#161719", panel="#191A1D", panel2="#1F2024", panel3="#26282C",
        border="#2C2E33", border2="#34373C", border3="#404349",
        text="#ECEDEF", text2="#D8DADE", text3="#C6C9CE",
        muted="#93969C", faint="#61646A",
        accent="#9AA4B2", accent_dark="#8892A0", accent_light="#AEB7C4", accent_soft="#DDE2E9",
    ),
    "warm": dict(
        _THEME_SEED,
        label="暖夜",
        bg_top="#241B16", bg_bottom="#150E0A",
        panel0="#1D1611", panel="#211913", panel2="#2A2018", panel3="#33261C",
        border="#3A2C21", border2="#463527", border3="#55412F",
        text="#F2E8DE", text2="#E2D5C8", text3="#D3C3B2",
        muted="#A6907C", faint="#6E5B4A",
        accent="#E08A5C", accent_dark="#C87349", accent_light="#F0A277", accent_soft="#F6D3BC",
    ),
    "plum": dict(
        _THEME_SEED,
        label="暗紫",
        bg_top="#211A2A", bg_bottom="#120E18",
        panel0="#191320", panel="#1C1624", panel2="#241C2E", panel3="#2C2338",
        border="#332942", border2="#3E3250", border3="#4C3E60",
        text="#EEE7F5", text2="#DBD2E6", text3="#C9BEDA",
        muted="#9E92B4", faint="#6A5F7C",
        accent="#B07CD8", accent_dark="#9765BF", accent_light="#C293E6", accent_soft="#E3CDF4",
    ),
}

THEME_ORDER = ["midnight", "graphite", "warm", "plum"]
_THEME_NAMES = {"午夜蓝": "midnight", "石墨灰": "graphite", "暖夜": "warm", "暗紫": "plum"}

_ACTIVE_THEME = "midnight"


def theme_key(value):
    """接受 key 或中文名，返回合法的主题 key。"""
    v = str(value or "").strip()
    if v in THEMES:
        return v
    return _THEME_NAMES.get(v, "midnight")


def set_theme(value):
    global _ACTIVE_THEME
    _ACTIVE_THEME = theme_key(value)
    return _ACTIVE_THEME


def current_theme():
    return _ACTIVE_THEME


def theme_label(key=None):
    return THEMES[theme_key(key or _ACTIVE_THEME)]["label"]


def colors(key=None):
    """当前主题的表层色（供窗口/背景绘制使用）。"""
    return THEMES[theme_key(key or _ACTIVE_THEME)]


def _theme_map(target):
    """把深蓝主题的色值映射到目标主题。"""
    t = THEMES[theme_key(target)]
    out = {}
    for k, old in _THEME_SEED.items():
        new = t.get(k, old)
        if new.lower() != old.lower():
            out[old.lower()] = new
    return out


_BG_PRESETS = {
    "theme": ("跟随主题", None, None),
    "navy": ("深蓝", "#0E1626", "#070B12"),
    "graphite": ("石墨", "#17181B", "#0B0C0E"),
    "warm": ("暖夜", "#251A12", "#120C08"),
    "black": ("纯黑", "#0A0A0B", "#000000"),
}


def bg_keys():
    return list(_BG_PRESETS.keys())


def bg_label(key):
    return _BG_PRESETS.get(str(key or "theme"), _BG_PRESETS["theme"])[0]


def bg_gradient(preset="theme", key=None):
    """返回 (顶部色, 底部色)。"""
    preset = str(preset or "theme")
    top, bottom = _BG_PRESETS.get(preset, (None, None, None))[1:3]
    if not top:
        t = colors(key)
        top, bottom = t["bg_top"], t["bg_bottom"]
    return top, bottom


_FONT_SCALE = 1.0


def _apply_theme(sheet, key=None):
    """按主题替换色值（先长后短，避免 #181C25 被 #181C2 之类的片段误伤）。"""
    mp = _theme_map(key or _ACTIVE_THEME)
    if not mp:
        return sheet
    for old_hex in sorted(mp, key=len, reverse=True):
        sheet = _re.sub(_re.escape(old_hex), mp[old_hex], sheet, flags=_re.IGNORECASE)
    return sheet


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

    return _apply_theme(_re.sub(r"font-size:\s*(\d+)px", _sub, APP_QSS))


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

