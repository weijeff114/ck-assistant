# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only

import os
import sys
import base64
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel, 
                             QPushButton, QGraphicsDropShadowEffect, QFrame, 
                             QHBoxLayout, QDialog, QLineEdit, QFormLayout, 
                             QMessageBox, QSizeGrip, QComboBox, QTabWidget,
                             QFileDialog, QTextBrowser, QTextEdit, QListWidget, 
                             QListWidgetItem, QSlider, QInputDialog, QCheckBox,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QSystemTrayIcon, QMenu, QAction, QScrollArea,
                             QGraphicsOpacityEffect,
                             QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QRectF, QEvent, QPropertyAnimation
from PyQt5.QtGui import QColor, QPainter, QPixmap, QPainterPath, QImage, QLinearGradient, QIcon, QFont
import engine
from engine import (load_config, save_config, DEFAULT_CONFIG, load_history, 
                    clear_history, clear_context, extract_style_from_sample, delete_history_item)
from ui_worker import Worker
_ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
MASCOT_PATH = os.path.join(_ASSET_DIR, "mascot-anime.png")
MASCOT_FLAT_PATH = os.path.join(_ASSET_DIR, "mascot.png")
MASCOT_FILES = {
    "idle": "mascot-anime.png",
    "greet": "mascot-greet.png",
    "think": "mascot-think.png",
    "happy": "mascot-happy.png",
    "smug": "mascot-smug.png",
    "worried": "mascot-worried.png",
    "sorry": "mascot-sorry.png",
    "wink": "mascot-wink.png",
}
MASCOT_TEXT = {
    "idle": ("准备好了", "贴一段聊天记录，我给你三个回法"),
    "greet": ("我回来了", "贴一段聊天记录，我帮你看怎么回"),
    "think": ("正在看这段聊天…", "通常 10–30 秒，取决于模型速度"),
    "happy": ("看完了", "下面就是判断和三个回法"),
    "smug": ("这把稳了", "好感度很高，按第一条回就行"),
    "worried": ("这话有点险", "危险等级偏高，建议先降火"),
    "sorry": ("这次没看成", "检查一下 API Key 或网络，再点一次"),
    "wink": ("已经复制了", "直接粘给对方就行"),
}
ICON_PATH = os.path.join(_ASSET_DIR, "app-icon-64.png")
import theme
from theme import qss, hi_dpi_pixmap

class BackgroundFrame(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.bg_image = ""
        self.bg_preset = "theme"
        self.setObjectName("container")
    def set_preset(self, preset):
        self.bg_preset = str(preset or "theme")
        self.update()
    def set_bg_image(self, path):
        self.bg_image = path
        self.update()
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(0, 0, self.width(), self.height())
        path = QPainterPath()
        path.addRoundedRect(rect, 24, 24)
        painter.setClipPath(path)
        painter.fillRect(rect, QColor(theme.colors()['panel']))
        if self.bg_image and os.path.exists(self.bg_image):
            pixmap = QPixmap(self.bg_image)
            if not pixmap.isNull():
                scaled_pix = pixmap.scaled(self.width(), self.height(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                painter.drawPixmap((self.width() - scaled_pix.width()) // 2, (self.height() - scaled_pix.height()) // 2, scaled_pix)
                painter.fillRect(rect, QColor(15, 15, 20, 210))
            else: self.draw_gradient(painter, rect)
        else: self.draw_gradient(painter, rect)
        painter.setPen(QColor(255, 255, 255, 16))
        painter.drawRoundedRect(rect, 24, 24)
    def draw_gradient(self, painter, rect):
        top, bottom = theme.bg_gradient(self.bg_preset)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor(top))
        gradient.setColorAt(1, QColor(bottom))
        painter.fillRect(rect, gradient)

class ProfileDialog(QDialog):
    def __init__(self, session_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"设定对象：{session_name}")
        self.setFixedSize(420, 240)
        self.setStyleSheet(qss())
        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 18)
        layout.setSpacing(12)
        tip = QLabel("简述这个人是谁、你们什么关系")
        tip.setObjectName("muted")
        layout.addWidget(tip)
        self.profile_input = QTextEdit()
        self.profile_input.setPlaceholderText("例如：女，25岁，女朋友，最近在减肥，情绪敏感；\n或者：男，45岁，直属领导，严肃古板，看重结果。")
        config = load_config()
        current_profile = config.get("session_profiles", {}).get(session_name, "")
        self.profile_input.setText(current_profile)
        layout.addWidget(self.profile_input)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        btn_layout.addStretch()
        btn_cancel = QPushButton("取消")
        btn_cancel.setObjectName("ghost")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("保存")
        btn_save.setObjectName("primary")
        btn_save.setFixedSize(96, 36)
        btn_save.clicked.connect(self.save_profile)
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)
    def save_profile(self):
        self.accept()
from ui_settings import SettingsDialog


class CfWindow(QWidget):

    def paintEvent(self, event):
        """手绘一圈柔和阴影（不用 QGraphicsEffect，避免它离屏渲染时丢像素）。

        窗口四周留 14px 透明边；从外向内叠 14 圈半透明黑，越靠里越深，
        看起来就是容器外面的一层光晕。容器自己再画圆角实底，所以不会再透出桌面。
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        margin = 14
        for i in range(margin, 0, -1):
            alpha = int(5 + (margin - i) * 1.6)   # 5 → 26
            path = QPainterPath()
            path.addRoundedRect(
                QRectF(i, i + 1, w - 2 * i, h - 2 * i), 24 + i * 0.6, 24 + i * 0.6
            )
            painter.fillPath(path, QColor(0, 0, 0, alpha))
    update_signal = pyqtSignal(dict)
    analyze_requested = pyqtSignal()
    regenerate_requested = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.update_signal.connect(self.update_data)
        self._drag_pos = None
        self.is_history_open = False
        self.current_image_base64 = None
        self.last_analysis_data = None
        self.initUI()
        self.initTray()
    def initUI(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(460, 600)
        self.resize(600, 940)
        self.setWindowTitle("Cf 聊天助手 v3.1")
        self.setStyleSheet(qss())

        main_outer_layout = QHBoxLayout(self)
        main_outer_layout.setContentsMargins(14, 14, 14, 14)
        main_outer_layout.setSpacing(10)

        self.container = BackgroundFrame()
        # 注意：这里以前挂过 QGraphicsDropShadowEffect，但它会把容器渲染到离屏位图，
        # 在 1px 边上留下透明的缝（深色壁纸下表现为一条亮线），所以去掉阴影，只留边框。

        self.inner_layout = QVBoxLayout(self.container)
        self.inner_layout.setContentsMargins(22, 18, 22, 16)
        self.inner_layout.setSpacing(11)

        config = load_config()

        # ---------- 第一行：标题 · 会话 · 窗口按钮 ----------
        top_bar1 = QHBoxLayout()
        top_bar1.setSpacing(8)
        self.title_bar = QLabel("Cf 助手")
        self.title_bar.setObjectName("appTitle")
        self.session_combo = QComboBox()
        for s in config.get("sessions", ["默认单聊"]):
            self.session_combo.addItem(s)
        self.session_combo.setCurrentText(config.get("current_session", "默认单聊"))
        self.session_combo.setMinimumWidth(104)
        self.session_combo.currentIndexChanged.connect(self.change_session)
        self.btn_add_session = QPushButton("＋")
        self.btn_add_session.setObjectName("icon")
        self.btn_add_session.setFixedSize(24, 24)
        self.btn_add_session.setToolTip("新建会话")
        self.btn_add_session.setCursor(Qt.PointingHandCursor)
        self.btn_add_session.clicked.connect(self.add_session)
        self.btn_minimize = QPushButton("－")
        self.btn_minimize.setObjectName("iconMin")
        self.btn_minimize.setFixedSize(26, 26)
        self.btn_minimize.setToolTip("最小化")
        self.btn_minimize.setCursor(Qt.PointingHandCursor)
        self.btn_minimize.clicked.connect(self.showMinimized)
        self.btn_close = QPushButton("×")
        self.btn_close.setObjectName("iconClose")
        self.btn_close.setFixedSize(26, 26)
        self.btn_close.setToolTip("关闭")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.clicked.connect(self.close)
        top_bar1.addWidget(self.title_bar)
        top_bar1.addStretch()
        top_bar1.addWidget(self.session_combo)
        top_bar1.addWidget(self.btn_add_session)
        top_bar1.addSpacing(4)
        top_bar1.addWidget(self.btn_minimize)
        top_bar1.addWidget(self.btn_close)
        self.inner_layout.addLayout(top_bar1)

        # ---------- 第二行：模式 · 模型 · 对象设定 · 更多 ----------
        top_bar2 = QHBoxLayout()
        top_bar2.setSpacing(8)
        self.chat_mode_combo = QComboBox()
        self.chat_mode_combo.addItem("单聊", "single")
        self.chat_mode_combo.addItem("水群", "group")
        self.chat_mode_combo.setCurrentIndex(0 if config.get("chat_mode") == "single" else 1)
        self.chat_mode_combo.currentIndexChanged.connect(self.change_chat_mode)
        self.provider_combo = QComboBox()
        self.provider_combo.setMinimumWidth(120)
        self.provider_combo.currentIndexChanged.connect(self.change_provider)
        self.btn_profile = QPushButton("对象设定")
        self.btn_profile.setObjectName("chip")
        self.btn_profile.setFixedHeight(26)
        self.btn_profile.setCursor(Qt.PointingHandCursor)
        self.btn_profile.clicked.connect(self.edit_profile)
        self.btn_more = QPushButton("⋯")
        self.btn_more.setObjectName("icon")
        self.btn_more.setFixedSize(26, 26)
        self.btn_more.setCursor(Qt.PointingHandCursor)

        more_menu = QMenu(self)
        action_history = QAction("历史记录", self)
        action_history.triggered.connect(self.toggle_history)
        action_help = QAction("帮助与排错", self)
        action_help.triggered.connect(self.open_help)
        action_settings = QAction("设置", self)
        action_settings.triggered.connect(self.open_settings)
        action_clear_context = QAction("清空当前记忆", self)
        action_clear_context.triggered.connect(self.clear_memory)
        more_menu.addAction(action_history)
        more_menu.addAction(action_clear_context)
        more_menu.addSeparator()
        more_menu.addAction(action_help)
        more_menu.addAction(action_settings)
        self.btn_more.setMenu(more_menu)

        top_bar2.addWidget(self.chat_mode_combo)
        top_bar2.addWidget(self.provider_combo)
        top_bar2.addWidget(self.btn_profile)
        top_bar2.addStretch()
        top_bar2.addWidget(self.btn_more)
        self.inner_layout.addLayout(top_bar2)

        line = QFrame()
        line.setObjectName("divider")
        line.setFixedHeight(1)
        self.inner_layout.addWidget(line)

        # ---------- 截图预览 ----------
        self.image_preview = QLabel()
        self.image_preview.setObjectName("imagePreview")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setVisible(False)
        self.image_preview.setFixedHeight(118)
        self.inner_layout.addWidget(self.image_preview)

        self.btn_clear_image = QPushButton("移除图片")
        self.btn_clear_image.setObjectName("danger")
        self.btn_clear_image.setVisible(False)
        self.btn_clear_image.setCursor(Qt.PointingHandCursor)
        self.btn_clear_image.clicked.connect(self.clear_image)
        self.inner_layout.addWidget(self.btn_clear_image, 0, Qt.AlignRight)

        # ---------- 心情 · 前情提要 ----------
        mood_layout = QHBoxLayout()
        mood_layout.setSpacing(8)
        self.mood_combo = QComboBox()
        self.mood_combo.setEditable(True)
        self.mood_combo.addItems(["平静", "开心", "烦躁", "委屈", "高冷", "敷衍", "发疯"])
        mood_label = QLabel("心情")
        mood_label.setObjectName("muted")
        self.btn_background = QPushButton("前情提要")
        self.btn_background.setObjectName("chip")
        self.btn_background.setCursor(Qt.PointingHandCursor)
        self.btn_background.setToolTip("补充你们的背景关系，分析会更准")
        self.btn_background.clicked.connect(self.edit_background)
        mood_layout.addWidget(mood_label)
        mood_layout.addWidget(self.mood_combo, stretch=1)
        mood_layout.addWidget(self.btn_background)
        self.inner_layout.addLayout(mood_layout)

        # ---------- 工具行：世界书 · 联网查梗 · 情景 ----------
        tool_layout = QHBoxLayout()
        tool_layout.setSpacing(8)

        try:
            from engine import list_lorebooks
            self.lorebook_combo = QComboBox()
            self.lorebook_combo.addItem("不用世界书")
            for bn in list_lorebooks():
                self.lorebook_combo.addItem(bn)
        except Exception:
            self.lorebook_combo = QComboBox()
            self.lorebook_combo.addItem("不用世界书")
        self.lorebook_combo.setToolTip("选择一本世界书作为背景设定")
        tool_layout.addWidget(self.lorebook_combo)

        self.btn_manage_lorebook = QPushButton("管理")
        self.btn_manage_lorebook.setObjectName("chip")
        self.btn_manage_lorebook.setCursor(Qt.PointingHandCursor)
        self.btn_manage_lorebook.clicked.connect(self.manage_lorebooks)
        tool_layout.addWidget(self.btn_manage_lorebook)

        self.search_check = QCheckBox("联网查梗")
        self.search_check.setToolTip("分析前先上网查一下聊天里出现的梗")
        tool_layout.addWidget(self.search_check)

        self.scenario_combo = QComboBox()
        try:
            from engine import known_scenarios
            self.scenario_combo.addItem("无情景")
            for sc in known_scenarios():
                self.scenario_combo.addItem(sc)
        except Exception:
            self.scenario_combo.addItem("无情景")
        self.scenario_combo.setToolTip("按某种场景给建议，比如初次聊天、道歉")
        tool_layout.addWidget(self.scenario_combo)
        tool_layout.addStretch()
        self.inner_layout.addLayout(tool_layout)

        # ---------- 输入 ----------
        self.input_box = QTextEdit()
        self.input_box.setPlaceholderText("把聊天记录贴在这里，或复制到剪贴板后按 Ctrl+Shift+J")
        # 最小高度给个小值，窗口矮的时候允许它被压下去，否则会盖住上一行
        self.input_box.setMinimumHeight(90)
        self.input_box.setMaximumHeight(210)
        self.input_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.inner_layout.addWidget(self.input_box)

        self.btn_analyze = QPushButton("开始分析")
        self.btn_analyze.setObjectName("primary")
        self.btn_analyze.setCursor(Qt.PointingHandCursor)
        self.btn_analyze.clicked.connect(self.analyze_requested.emit)
        self.inner_layout.addWidget(self.btn_analyze)

        line2 = QFrame()
        line2.setObjectName("divider")
        line2.setFixedHeight(1)
        self.inner_layout.addWidget(line2)

        # ---------- 结果区 ----------
        self.label_content = QLabel()
        self.label_content.setWordWrap(True)
        self.label_content.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.label_content.setObjectName("muted")
        self.label_content.setText("")
        self.label_content.setVisible(False)

        self.empty_state = QWidget()
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(0, 26, 0, 0)
        empty_layout.setSpacing(10)
        self.empty_pic = QLabel()
        self.empty_pic.setAlignment(Qt.AlignCenter)
        if os.path.exists(MASCOT_PATH):
            pix = QPixmap(MASCOT_PATH)
            self.empty_pic.setPixmap(hi_dpi_pixmap(self.empty_pic, pix, 190))
        empty_layout.addWidget(self.empty_pic)
        self.empty_title = QLabel("准备好了")
        self.empty_title.setObjectName("emptyTitle")
        self.empty_title.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(self.empty_title)
        self.empty_sub = QLabel("贴一段聊天记录，我给你三个回法")
        self.empty_sub.setObjectName("faint")
        self.empty_sub.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(self.empty_sub)
        # 结果区做成可滚动，回复多了也不会把窗口撑破
        self.result_scroll = QScrollArea()
        self.result_scroll.setObjectName("resultScroll")
        self.result_scroll.setWidgetResizable(True)
        self.result_scroll.setFrameShape(QFrame.NoFrame)
        self.result_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.result_widget = QWidget()
        self.result_layout = QVBoxLayout(self.result_widget)
        self.result_layout.setContentsMargins(0, 0, 4, 0)
        self.result_layout.setSpacing(10)

        self.result_layout.addWidget(self.empty_state)
        self.result_layout.addWidget(self.label_content)

        self.persona_label = QLabel()
        self.persona_label.setWordWrap(True)
        self.persona_label.setVisible(False)
        self.persona_label.setObjectName("card")
        self.result_layout.addWidget(self.persona_label)

        self.advice_label = QLabel()
        self.advice_label.setWordWrap(True)
        self.advice_label.setVisible(False)
        self.advice_label.setObjectName("advice")
        self.result_layout.addWidget(self.advice_label)

        # 结果区变窄时（例如打开历史面板）允许富文本重新排版，而不是被裁掉
        for _lb in (self.label_content, self.persona_label, self.advice_label):
            _lb.setMinimumWidth(0)
            _lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        self.replies_container_layout = QVBoxLayout()
        self.replies_container_layout.setSpacing(8)
        self.result_layout.addLayout(self.replies_container_layout)

        self.btn_regen_all = QPushButton("全部重新生成")
        self.btn_regen_all.setObjectName("chip")
        self.btn_regen_all.setVisible(False)
        self.btn_regen_all.setCursor(Qt.PointingHandCursor)
        self.btn_regen_all.clicked.connect(self.on_regenerate_all)
        self.result_layout.addWidget(self.btn_regen_all)
        self.result_layout.addStretch()

        self.result_scroll.setWidget(self.result_widget)
        self.inner_layout.addWidget(self.result_scroll, stretch=1)

        # ---------- 底部 ----------
        bottom_bar = QHBoxLayout()
        self.hint_label = QLabel("Esc 关闭 · 拖动窗口移动 · 右下角拉伸")
        self.hint_label.setObjectName("faint")
        bottom_bar.addWidget(self.hint_label)
        bottom_bar.addStretch()
        self.sizegrip = QSizeGrip(self)
        self.sizegrip.setFixedSize(12, 12)
        bottom_bar.addWidget(self.sizegrip, 0, Qt.AlignBottom | Qt.AlignRight)
        self.inner_layout.addLayout(bottom_bar)

        main_outer_layout.addWidget(self.container, stretch=1)

        # ---------- 历史记录侧栏 ----------
        self.history_panel = QFrame()
        self.history_panel.setObjectName("panel")
        self.history_panel.setVisible(False)
        self.history_panel.setFixedWidth(232)
        history_layout = QVBoxLayout(self.history_panel)
        history_layout.setContentsMargins(14, 14, 14, 14)
        history_layout.setSpacing(10)
        self.title_his = QLabel("历史记录")
        self.title_his.setObjectName("panelTitle")
        history_layout.addWidget(self.title_his)
        self.hist_search = QLineEdit()
        self.hist_search.setPlaceholderText("搜索历史（关键词 / 日期）")
        self.hist_search.setClearButtonEnabled(True)
        self.hist_search.textChanged.connect(lambda _t: self.refresh_history_list())
        history_layout.addWidget(self.hist_search)
        self.history_list = QListWidget()
        self.history_list.setWordWrap(True)
        self.history_list.itemClicked.connect(self.load_history_item)
        history_layout.addWidget(self.history_list, 1)
        row_hist = QHBoxLayout()
        btn_del_one = QPushButton("删除选中")
        btn_del_one.setObjectName("danger")
        btn_del_one.setCursor(Qt.PointingHandCursor)
        btn_del_one.clicked.connect(self.delete_selected_history)
        btn_clear_hist = QPushButton("清空")
        btn_clear_hist.setObjectName("ghost")
        btn_clear_hist.setCursor(Qt.PointingHandCursor)
        btn_clear_hist.clicked.connect(self.clear_all_history)
        row_hist.addWidget(btn_del_one, 1)
        row_hist.addWidget(btn_clear_hist)
        history_layout.addLayout(row_hist)
        main_outer_layout.addWidget(self.history_panel)

        self.apply_background(config.get("background_image", ""), config.get("bg_preset", "theme"))
        self.refresh_provider_combo()

    def initTray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_candidates = [ICON_PATH, os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")]
        icon_path = next((p for p in icon_candidates if os.path.exists(p)), None)
        if icon_path:
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            pixmap = QPixmap(64, 64)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            gradient = QLinearGradient(0, 0, 64, 64)
            gradient.setColorAt(0, QColor(0, 230, 118))
            gradient.setColorAt(1, QColor(0, 191, 255))
            painter.setBrush(gradient)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(2, 2, 60, 60)
            painter.setPen(QColor(255, 255, 255))
            font = QFont("Arial", 28, QFont.Bold)
            painter.setFont(font)
            painter.drawText(pixmap.rect(), Qt.AlignCenter, "Cf")
            painter.end()
            self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("Cf 聊天助手 v3.1")
        tray_menu = QMenu()
        show_action = QAction("显示主界面", self)
        show_action.triggered.connect(self.show_window)
        quit_action = QAction("彻底退出", self)
        quit_action.triggered.connect(self.quit_app)
        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()
    def on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.DoubleClick, QSystemTrayIcon.Trigger):
            self.show_window()
    def show_window(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()
    def quit_app(self):
        self.tray_icon.hide()
        QApplication.instance().quit()
    def closeEvent(self, event):
        event.ignore()
        self.hide()
        self.tray_icon.showMessage("Cf 助手", "已最小化到系统托盘，双击图标重新打开。", QSystemTrayIcon.Information, 2000)
    def clear_memory(self):
        session_name = self.session_combo.currentText()
        clear_context(session_name)
        self.show_status(f"🧠 会话【{session_name}】的上下文记忆已清空")
    def refresh_provider_combo(self):
        self.provider_combo.blockSignals(True)
        self.provider_combo.clear()
        config = load_config()
        providers = config.get("custom_providers", {})
        current = config.get("current_provider", "")
        for name in providers:
            self.provider_combo.addItem(name)
        if current in providers:
            self.provider_combo.setCurrentText(current)
        self.provider_combo.blockSignals(False)
    def change_provider(self, index):
        config = load_config()
        config["current_provider"] = self.provider_combo.currentText()
        save_config(config)
        self.show_status(f"已切换 API 配置：{config['current_provider']}")
    def edit_profile(self):
        session_name = self.session_combo.currentText()
        dialog = ProfileDialog(session_name, self)
        if dialog.exec_() == QDialog.Accepted:
            profile_text = dialog.profile_input.toPlainText().strip()
            config = load_config()
            config.setdefault("session_profiles", {})[session_name] = profile_text
            save_config(config)
            self.show_status(f"已更新【{session_name}】的对象简介")
    def edit_background(self):
        session_name = self.session_combo.currentText()
        config = load_config()
        current_bg = config.get("session_backgrounds", {}).get(session_name, "")
        dialog = QDialog(self)
        dialog.setWindowTitle(f"编辑【{session_name}】的前情提要")
        dialog.setFixedSize(450, 300)
        dialog.setStyleSheet(qss())
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 18)
        layout.setSpacing(10)
        tip = QLabel("之前发生过、会影响这次对话的事")
        tip.setObjectName("muted")
        layout.addWidget(tip)
        bg_input = QTextEdit()
        bg_input.setPlainText(current_bg)
        bg_input.setPlaceholderText("例如：昨天她过生日，我因为加班忘记给她买礼物了。")
        layout.addWidget(bg_input)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        btn_layout.addStretch()
        btn_save = QPushButton("保存")
        btn_save.setObjectName("primary")
        btn_save.setFixedSize(96, 36)
        btn_cancel = QPushButton("取消")
        btn_cancel.setObjectName("ghost")
        btn_cancel.setFixedWidth(72)
        def save_bg():
            text = bg_input.toPlainText().strip()
            config.setdefault("session_backgrounds", {})[session_name] = text
            save_config(config)
            self.show_status(f"已保存【{session_name}】的前情提要")
            dialog.accept()
        btn_save.clicked.connect(save_bg)
        btn_cancel.clicked.connect(dialog.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        dialog.exec_()
    def set_image_preview(self, base64_str):
        self.current_image_base64 = base64_str
        image_data = base64.b64decode(base64_str)
        image = QImage()
        image.loadFromData(image_data)
        pixmap = QPixmap.fromImage(image)
        scaled_pix = pixmap.scaled(400, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_preview.setPixmap(scaled_pix)
        self.image_preview.setVisible(True)
        self.btn_clear_image.setVisible(True)
        self.show_status("已读取剪贴板图片")
    def clear_image(self):
        self.current_image_base64 = None
        self.image_preview.clear()
        self.image_preview.setVisible(False)
        self.btn_clear_image.setVisible(False)
    def change_session(self, index):
        session_name = self.session_combo.currentText()
        config = load_config()
        config["current_session"] = session_name
        save_config(config)
        self.title_his.setText(f"📜 {session_name}")
        if self.is_history_open: self.refresh_history_list()
        self.show_status(f"已切换至会话：{session_name}")
    def add_session(self):
        text, ok = QInputDialog.getText(self, "新建会话", "请输入会话名称（例如：张三、摸鱼群）：")
        if ok and text.strip():
            session_name = text.strip()
            config = load_config()
            if session_name not in config.get("sessions", []):
                config.setdefault("sessions", []).append(session_name)
                config["current_session"] = session_name
                save_config(config)
                self.session_combo.addItem(session_name)
                self.session_combo.setCurrentText(session_name)
    def changeEvent(self, event):
        if event.type() == QEvent.WindowStateChange:
            if self.isMinimized(): pass
            else:
                self.activateWindow()
                self.raise_()
        super().changeEvent(event)
    def toggle_history(self):
        self.is_history_open = not self.is_history_open
        if self.is_history_open:
            self.history_panel.setVisible(True)
            # 历史面板开着时允许窗口变宽，但不要锁死最小宽度（否则缩回去会留下缝）
            self.setMinimumWidth(460)
            self.resize(max(800, self.width()), self.height())
            self.refresh_history_list()
        else:
            self.history_panel.setVisible(False)
            self.setMinimumWidth(460)
            self.resize(580, self.height())
    def refresh_history_list(self):
        self.history_list.clear()
        session_name = self.session_combo.currentText()
        records = load_history(session_name)
        query = ""
        if hasattr(self, "hist_search"):
            query = (self.hist_search.text() or "").strip().lower()
        for idx, r in enumerate(records):
            if not isinstance(r, dict):
                continue
            when = str(r.get("time") or "")
            preview = str(r.get("input") or r.get("full_input") or "")
            if query:
                hay = (when + " " + preview + " " + str(r.get("full_input") or "")).lower()
                if query not in hay:
                    continue
            _u = (r.get("result") or {}).get("_usage") or {}
            _tok = _u.get("total") or 0
            _tail = ""
            if _tok:
                try:
                    from usage import fmt as _fmt_tok

                    _tail = "  ·  %s tok" % _fmt_tok(_tok)
                except Exception:
                    _tail = ""
            item = QListWidgetItem(f"{when}{_tail}\n{preview[:60]}")
            item.setData(Qt.UserRole, r)
            item.setData(Qt.UserRole + 1, idx)
            self.history_list.addItem(item)
    def load_history_item(self, item):
        record = item.data(Qt.UserRole)
        if record:
            self.input_box.setText(record.get("full_input", ""))
            self.update_data(record.get("result", {}))
            self.show_status("已加载历史记录")
    def delete_selected_history(self):
        item = self.history_list.currentItem()
        if item is None:
            self.show_status("先选中一条历史记录")
            return
        idx = item.data(Qt.UserRole + 1)
        reply = QMessageBox.question(
            self, "确认", "删除这一条历史记录？", QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        if delete_history_item(self.session_combo.currentText(), idx):
            self.refresh_history_list()
            self.show_status("这一条已删除")
        else:
            self.show_status("删除失败，看 cf_app_log.txt")

    def clear_all_history(self):
        reply = QMessageBox.question(self, "确认", "确定要清空当前会话的历史记录吗？", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            clear_history(self.session_combo.currentText())
            self.refresh_history_list()
            self.show_status("历史记录已清空")
    def get_extra_options(self):
        """返回当前界面上工具行的状态，供 main.py 传给 analyze_chat。

        {
            'selected_lorebooks': [名字, ...],
            'use_web_search': bool,
            'scenario': '名称' 或 ''
        }
        """
        info = {
            "selected_lorebooks": [],
            "use_web_search": self.search_check.isChecked() if hasattr(self, 'search_check') else False,
            "scenario": "",
        }
        # 世界书
        try:
            from engine import load_config
            cfg = load_config()
            info["selected_lorebooks"] = cfg.get("selected_lorebooks", []) or []
        except Exception:
            pass
        # 情景
        try:
            sc = self.scenario_combo.currentText()
            if sc and sc != "关闭":
                info["scenario"] = sc
        except Exception:
            pass
        return info

    def manage_lorebooks(self):
        """打开多世界书管理对话框。"""
        dlg = LorebookManagerDialog(self)
        dlg.exec_()
        # 重新加载下拉列表（若世界书有增删）
        try:
            from engine import list_lorebooks
            current = self.lorebook_combo.currentText()
            self.lorebook_combo.clear()
            self.lorebook_combo.addItem("📚 不用世界书")
            for bn in list_lorebooks():
                self.lorebook_combo.addItem(bn)
            idx = self.lorebook_combo.findText(current)
            self.lorebook_combo.setCurrentIndex(idx if idx >= 0 else 0)
        except Exception:
            pass

    def open_help(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Cf 助手 - 帮助与排错")
        dialog.setFixedSize(540, 600)
        dialog.setStyleSheet(qss())
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setStyleSheet("QTextBrowser { background: transparent; border: none; color: #C9D1E0; font-size: 13px; }")
        html_content = """
        <h3 style='color: #E6E9EF; font-weight: 600;'>Cf 助手 v3.1</h3>
        <p style='color: #8A92A3;'>贴一段聊天记录，我给你三个回法，外加对方在想什么。</p>
        <p style='color: #5B8CFF; font-weight: 600; margin-bottom: 4px;'>快捷键</p>
        <ul style='margin-top: 0;'>
            <li><b>Ctrl+Shift+J</b>：优先分析输入框内容（含图片），否则分析剪贴板</li>
            <li><b>Ctrl+Shift+S</b>：打开设置</li>
            <li><b>Ctrl+Shift+Q</b>：彻底退出</li>
        </ul>
        <p style='color: #5B8CFF; font-weight: 600; margin-bottom: 4px;'>世界书</p>
        <ul style='margin-top: 0;'>
            <li>「管理」打开面板：列表 / JSON 编辑器 / 启用勾选</li>
            <li><b>AI 编书</b>：给个主题，自动联网找资料并生成一本知识包</li>
            <li><b>联网查梗</b>：查某个黑话的意思，结果可复制进知识包</li>
        </ul>
        <p style='color: #5B8CFF; font-weight: 600; margin-bottom: 4px;'>表情与提示</p>
        <ul style='margin-top: 0;'>
            <li>分析时小助手变成<b>思考</b>脸，失败时变成<b>抱歉</b>脸</li>
            <li>复制成功、分析完成、重新生成完成时，底部会弹一个小提示</li>
        </ul>
        <p style='color: #5B8CFF; font-weight: 600; margin-bottom: 4px;'>分析结果怎么看</p>
        <ul style='margin-top: 0;'>
            <li><b>表层判断</b>：字面意思；<b>真实意图</b>：最可能的潜台词</li>
            <li><b>好感度</b> 0–100，<b>危险等级</b> 0–10（越高越像要出事）</li>
            <li>点任意一条回复即可复制到剪贴板；<b>↻</b> 单独重写，<b>全部重新生成</b>换一批</li>
        </ul>
        <p style='color: #5B8CFF; font-weight: 600; margin-bottom: 4px;'>出问题怎么办</p>
        <ul style='margin-top: 0;'>
            <li>401 / 鉴权失败：设置里换一把有效的 Key</li>
            <li>模型无响应：检查「设置 → API 地址」是否可达</li>
            <li>日志在程序目录的 <code>cf_app_log.txt</code></li>
        </ul>
        """
        browser.setHtml(html_content)
        layout.addWidget(browser)
        btn_close = QPushButton("知道了")
        btn_close.setObjectName("primary")
        btn_close.setFixedHeight(40)
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)
        dialog.exec_()
    def apply_background(self, img_path, preset=None):
        if preset is not None:
            self.container.set_preset(preset)
        self.container.set_bg_image(img_path)
    def change_chat_mode(self, index):
        config = load_config()
        config["chat_mode"] = self.chat_mode_combo.itemData(index)
        save_config(config)
        mode_name = "单聊（一对一）" if config["chat_mode"] == "single" else "水群模式（多人）"
        self.show_status(f"已切换至：{mode_name}")
    # ---------- 小浮层提示（带吉祥物） ----------
    def _build_toast(self):
        self.toast = QFrame(self.container)
        self.toast.setObjectName("toast")
        lay = QHBoxLayout(self.toast)
        lay.setContentsMargins(12, 8, 16, 8)
        lay.setSpacing(8)
        self.toast_pic = QLabel()
        self.toast_pic.setFixedSize(40, 40)
        self.toast_pic.setAlignment(Qt.AlignCenter)
        self.toast_text = QLabel("")
        self.toast_text.setObjectName("toastText")
        lay.addWidget(self.toast_pic)
        lay.addWidget(self.toast_text)
        self.toast.hide()
        self._toast_anim = QPropertyAnimation(self.toast, b"pos", self)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self._fade_out_toast)

    def _place_toast(self):
        if not hasattr(self, "toast"):
            return
        c = self.container
        self.toast.adjustSize()
        x = (c.width() - self.toast.width()) // 2
        y = c.height() - self.toast.height() - 44
        self.toast.move(max(10, x), max(10, y))

    def show_toast(self, text, state="happy", msec=1800):
        """底部浮出一个小提示，带吉祥物表情。"""
        if not hasattr(self, "toast"):
            self._build_toast()
        path = os.path.join(_ASSET_DIR, MASCOT_FILES.get(state, MASCOT_FILES["idle"]))
        if os.path.exists(path):
            pix = QPixmap(path)
            if not pix.isNull():
                self.toast_pic.setPixmap(
                    hi_dpi_pixmap(self.toast_pic, pix, 40))
        self.toast_text.setText(text)
        self._place_toast()
        end_pos = self.toast.pos()
        self.toast.move(end_pos.x(), end_pos.y() + 12)
        self.toast.show()
        self.toast.raise_()
        self._toast_anim.stop()
        self._toast_anim.setDuration(160)
        self._toast_anim.setStartValue(self.toast.pos())
        self._toast_anim.setEndValue(end_pos)
        self._toast_anim.start()
        self._toast_timer.start(msec)

    def _fade_out_toast(self):
        if hasattr(self, "toast"):
            self.toast.hide()

    def update_progress(self, chars, tail=""):
        """流式接收中：把空态副标题换成已收到的字数，让人看到它在动。"""
        if getattr(self, "_mascot_state", "") != "think":
            return
        t = f"已收到 {chars:,} 字…"
        if tail:
            t = f"{t}　{tail}"
        self.empty_sub.setText(t)

    def set_mascot(self, state="idle", title=None, sub=None):
        """切换空态里的吉祥物表情。state: idle / think / happy / sorry"""
        name = MASCOT_FILES.get(state, MASCOT_FILES["idle"])
        path = os.path.join(_ASSET_DIR, name)
        if os.path.exists(path):
            pix = QPixmap(path)
            if not pix.isNull():
                self.empty_pic.setPixmap(
                    hi_dpi_pixmap(self.empty_pic, pix, 190))
        default_title, default_sub = MASCOT_TEXT.get(state, MASCOT_TEXT["idle"])
        self._mascot_state = state
        self.empty_title.setText(title or default_title)
        self.empty_sub.setText(sub or default_sub)
        self.empty_state.setVisible(True)

    def show_status(self, text, is_error=False):
        color = "#FF6B6B" if is_error else "#37C98B"
        self.hint_label.setText(text)
        self.hint_label.setStyleSheet(f"color: {color}; font-size: 11px; background: transparent;")
        QTimer.singleShot(3000, lambda: self.hint_label.setText("Esc 关闭 · 拖动窗口移动 · 右下角拉伸"))
    def show_error_dialog(self, msg):
        QMessageBox.critical(self, "Cf 助手出错", msg)
    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            config = load_config()
            current_chat_mode = config.get("chat_mode", "single")
            self.chat_mode_combo.blockSignals(True)
            self.chat_mode_combo.setCurrentIndex(0 if current_chat_mode == "single" else 1)
            self.chat_mode_combo.blockSignals(False)
            _want_h = int(config.get("input_height", 120) or 120)
            self.input_box.setMinimumHeight(90)
            self.input_box.setMaximumHeight(max(90, _want_h))
            self.apply_background(config.get("background_image", ""), config.get("bg_preset", "theme"))
            self.refresh_provider_combo()
            self.show_status("配置已保存")
    def _copy_reply(self, btn):
        QApplication.clipboard().setText(btn.property("reply_text"))
        original_text = btn.text()
        btn.setText("✅ 已复制到剪贴板！")
        QTimer.singleShot(1200, lambda: btn.setText(original_text))
        self.show_toast("已复制 · 直接粘给对方", "wink", 1600)

    def on_regenerate_single(self, text):
        reason, ok = QInputDialog.getText(self, "不满意", "哪里不满意？（例如：太官方了、太长了）")
        if ok and reason.strip():
            self.regenerate_requested.emit(reason.strip())

    def on_regenerate_all(self):
        reason, ok = QInputDialog.getText(self, "不满意", "对当前这批选项哪里不满意？")
        if ok and reason.strip():
            self.regenerate_requested.emit(reason.strip())

    def update_data(self, data):
        self.last_analysis_data = data
        surface = data.get("surface_answer", "分析中...")
        surface_probs = data.get("surface_probs", {})
        deep_intents = data.get("deep_intents", {})
        affinity = data.get("affinity_score", 50)
        danger = data.get("danger_level", 0)
        action = data.get("best_action", "无")
        action_advice = data.get("action_advice", "")
        persona_analysis = data.get("persona_analysis", {})
        if persona_analysis:
            persona_html = "<b>群友透视</b><br>"
            for name, trait in persona_analysis.items(): persona_html += f"<span style='color:#8A92A3'>{name}</span>：{trait}<br>"
            self.persona_label.setText(persona_html)
            self.persona_label.setVisible(True)
        else:
            self.persona_label.setVisible(False)
        if action_advice and action_advice.strip() and action_advice.strip() != "无":
            self.advice_label.setText(f"建议：{action_advice}")
            self.advice_label.setVisible(True)
        else:
            self.advice_label.setVisible(False)
        surface_html = " · ".join([f"{k} {v}%" for k, v in surface_probs.items()]) if surface_probs else "计算中…"
        deep_html = " · ".join([f"{k} {v}%" for k, v in deep_intents.items()]) if deep_intents else "分析中…"
        deep_top = max(deep_intents.items(), key=lambda kv: kv[1])[0] if deep_intents else "分析中…"
        if isinstance(affinity, (int, float)):
            a_color = "#37C98B" if affinity >= 80 else ("#F5B83D" if affinity >= 40 else "#FF6B6B")
            a_text = f"{affinity}"
        else:
            a_color = "#E6E9EF"
            a_text = str(affinity)
        try:
            danger_num = float(danger)
        except (TypeError, ValueError):
            danger_num = 0
        d_color = "#FF6B6B" if danger_num >= 7 else ("#F5B83D" if danger_num >= 4 else "#8A92A3")
        html = f"""<div style='font-family: "Microsoft YaHei UI", "Microsoft YaHei"; font-size: 13px;'>
<table width='100%' cellspacing='0' cellpadding='0' style='margin-bottom: 10px;'>
<tr>
<td style='color: #8A92A3; font-size: 11px;'>表层判断</td>
<td align='right' style='color: #8A92A3; font-size: 11px;'>真实意图</td>
</tr>
<tr>
<td style='color: #E6E9EF; font-size: 15px; font-weight: 600; padding-top: 3px;'>{surface}</td>
<td align='right' style='color: #BFD2FF; font-size: 15px; font-weight: 600; padding-top: 3px;'>{deep_top}</td>
</tr>
<tr>
<td colspan='2' style='color: #5A6272; font-size: 11px; padding-top: 4px;'>{surface_html}　|　{deep_html}</td>
</tr>
</table>
<table width='100%' cellspacing='0' cellpadding='0'>
<tr>
<td width='22%' style='color: #8A92A3; font-size: 11px;'>好感度</td>
<td width='22%' style='color: #8A92A3; font-size: 11px;'>危险等级 0-10</td>
<td style='color: #8A92A3; font-size: 11px;'>最佳动作</td>
</tr>
<tr>
<td style='color: {a_color}; font-size: 20px; font-weight: 600;'>{a_text}</td>
<td style='color: {d_color}; font-size: 20px; font-weight: 600;'>{danger}</td>
<td style='color: #BFD2FF; font-size: 14px; font-weight: 600;'>{action}</td>
</tr>
</table>
</div>"""
        self.empty_state.setVisible(False)
        self.label_content.setVisible(True)
        self.label_content.setText(html)
        
        self.clear_reply_buttons()
        
        replies = data.get("replies", [])
        for i, r in enumerate(replies):
            style = r.get('style', '建议')
            text = r.get('text', '')
            prediction = r.get('prediction', '')
            
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)
            
            btn = QLabel()
            btn.setWordWrap(True)
            btn.setAttribute(Qt.WA_Hover, True)
            btn.setCursor(Qt.PointingHandCursor)
            
            if style == "冒犯型":
                btn.setObjectName("replyDanger")
                display_text = f"[{style}·易被封号] {text}"
            elif style in ["发疯型", "更疯型"]:
                btn.setObjectName("replyMad")
                display_text = f"[{style}] {text}"
            else:
                btn.setObjectName("replyAccent" if style in ("稳妥型", "温柔型") else "reply")
                display_text = f"[{style}] {text}"

            if prediction:
                display_text += f"\n→ 预测对方：{prediction}"

            btn.setMinimumHeight(60)
            btn.setText(display_text)
            btn.setProperty("reply_text", text)
            btn.setToolTip("点一下复制这条")
            btn.mousePressEvent = lambda _ev, b=btn: self._copy_reply(b)
            row_layout.addWidget(btn, stretch=1)

            btn_bad = QPushButton("↻")
            btn_bad.setObjectName("icon")
            btn_bad.setFixedSize(40, 40)
            btn_bad.setCursor(Qt.PointingHandCursor)
            btn_bad.setToolTip("不满意，重写这一条")
            btn_bad.clicked.connect(lambda checked=False, t=text: self.on_regenerate_single(t))
            row_layout.addWidget(btn_bad)
            
            self.replies_container_layout.addLayout(row_layout)
            
        self.btn_regen_all.setVisible(len(replies) > 0)
        
        self.show()
        self.activateWindow()
        self.raise_()
        self.setFocus()

    def clear_reply_buttons(self):
        while self.replies_container_layout.count():
            item = self.replies_container_layout.takeAt(0)
            if item.layout():
                sub_layout = item.layout()
                while sub_layout.count():
                    sub_item = sub_layout.takeAt(0)
                    if sub_item.widget():
                        sub_item.widget().deleteLater()
                sub_layout.deleteLater()
            elif item.widget():
                item.widget().deleteLater()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            self.activateWindow()
            self.raise_()
            event.accept()
    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()
    def mouseReleaseEvent(self, event):
        self._drag_pos = None
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()


class LorebookManagerDialog(QDialog):
    """世界书管理：左边书目，右边「词条表格」（可增删改、上下移）+ JSON 高级视图。"""

    COLS = ("词条", "解释")

    def __init__(self, parent=None):
        super().__init__(parent)
        import json as _json

        self._json = _json
        self._current = None
        self._workers = []
        self._loading = False

        self.setWindowTitle("世界书管理")
        self.setModal(True)
        self.resize(880, 660)
        self.setStyleSheet(qss())

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        head = QLabel("世界书")
        head.setObjectName("panelTitle")
        root.addWidget(head)

        sub = QLabel("挑一本作为背景设定；一条词条一行，填好点保存。想让 AI 联网编一本就点「AI 编书」。")
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        root.addWidget(sub)

        body = QHBoxLayout()
        body.setSpacing(14)
        root.addLayout(body, stretch=1)

        # ---- 左：书目
        left = QVBoxLayout()
        left.setSpacing(6)
        left_title = QLabel("知识包")
        left_title.setObjectName("muted")
        left.addWidget(left_title)
        self.list_w = QListWidget()
        self.list_w.setObjectName("boxed")
        self.list_w.setFixedWidth(180)
        self.list_w.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_w.setTextElideMode(Qt.ElideRight)
        self.list_w.itemClicked.connect(self.on_select)
        left.addWidget(self.list_w, stretch=1)
        body.addLayout(left)

        # ---- 右：编辑器
        right = QVBoxLayout()
        right.setSpacing(8)
        body.addLayout(right, stretch=1)

        form_row = QHBoxLayout()
        form_row.setSpacing(8)
        name_label = QLabel("书名")
        name_label.setObjectName("muted")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("这本世界书叫什么")
        form_row.addWidget(name_label)
        form_row.addWidget(self.name_edit, stretch=1)
        right.addLayout(form_row)

        desc_row = QHBoxLayout()
        desc_row.setSpacing(8)
        desc_label = QLabel("背景")
        desc_label.setObjectName("muted")
        desc_label.setAlignment(Qt.AlignTop)
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("一段背景设定，例如：明日方舟的泰拉世界，源石与感染者……")
        self.desc_edit.setFixedHeight(64)
        desc_row.addWidget(desc_label)
        desc_row.addWidget(self.desc_edit, stretch=1)
        right.addLayout(desc_row)

        self.tabs = QTabWidget()
        right.addWidget(self.tabs, stretch=1)

        # 表格页
        table_page = QWidget()
        table_lay = QVBoxLayout(table_page)
        table_lay.setContentsMargins(10, 10, 10, 10)
        table_lay.setSpacing(8)

        self.table = QTableWidget(0, len(self.COLS))
        self.table.setHorizontalHeaderLabels(list(self.COLS))
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 160)
        self.table.setWordWrap(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(
            QTableWidget.DoubleClicked | QTableWidget.SelectedClicked | QTableWidget.EditKeyPressed
        )
        table_lay.addWidget(self.table, stretch=1)

        row_btn = QHBoxLayout()
        row_btn.setSpacing(8)
        self.btn_add_row = QPushButton("＋ 加词条")
        self.btn_add_row.setObjectName("chip")
        self.btn_add_row.clicked.connect(self.add_row)
        self.btn_del_row = QPushButton("－ 删除选中")
        self.btn_del_row.setObjectName("danger")
        self.btn_del_row.clicked.connect(self.del_rows)
        self.btn_up = QPushButton("↑ 上移")
        self.btn_up.setObjectName("chip")
        self.btn_up.clicked.connect(lambda: self.move_row(-1))
        self.btn_down = QPushButton("↓ 下移")
        self.btn_down.setObjectName("chip")
        self.btn_down.clicked.connect(lambda: self.move_row(1))
        row_btn.addWidget(self.btn_add_row)
        row_btn.addWidget(self.btn_del_row)
        row_btn.addWidget(self.btn_up)
        row_btn.addWidget(self.btn_down)
        row_btn.addStretch(1)
        self.row_count_label = QLabel("")
        self.row_count_label.setObjectName("muted")
        row_btn.addWidget(self.row_count_label)
        table_lay.addLayout(row_btn)
        self.tabs.addTab(table_page, "词条表格")

        # JSON 页（高级）
        json_page = QWidget()
        json_lay = QVBoxLayout(json_page)
        json_lay.setContentsMargins(10, 10, 10, 10)
        json_lay.setSpacing(8)
        json_hint = QLabel("直接改 JSON 也行；切回「词条表格」会按你改的内容重新排表（格式错了会提示）。")
        json_hint.setObjectName("muted")
        json_hint.setWordWrap(True)
        json_lay.addWidget(json_hint)
        self.editor = QTextEdit()
        self.editor.setPlaceholderText('{"name": "书名", "description": "简介", "terms": {"词条": "解释"}}')
        self.editor.setStyleSheet(
            "QTextEdit { font-family: Consolas, 'Courier New', monospace; font-size: 13px; }"
        )
        json_lay.addWidget(self.editor, stretch=1)
        self.tabs.addTab(json_page, "JSON")
        self.tabs.currentChanged.connect(self.on_tab_changed)

        # 应用启用
        self.apply_check = QCheckBox("设为当前会话启用（保存后立即生效）")
        right.addWidget(self.apply_check)

        # 工具行
        tool_row = QHBoxLayout()
        tool_row.setSpacing(8)
        self.btn_meme = QPushButton("联网查梗")
        self.btn_meme.setObjectName("chip")
        self.btn_meme.setToolTip("联网搜索某个梗/黑话的含义，结果可复制进知识包")
        self.btn_meme.clicked.connect(self.lookup_meme)
        self.btn_new = QPushButton("新建")
        self.btn_new.setObjectName("chip")
        self.btn_new.clicked.connect(self.new_book)
        self.btn_refresh = QPushButton("刷新")
        self.btn_refresh.setObjectName("chip")
        self.btn_refresh.clicked.connect(self.refresh_list)
        self.btn_del = QPushButton("删除本书")
        self.btn_del.setObjectName("danger")
        self.btn_del.clicked.connect(self.delete_book)
        self.btn_ai_book = QPushButton("AI 编书")
        self.btn_ai_book.setObjectName("chip")
        self.btn_ai_book.setToolTip("输入主题，AI 联网搜索并自动生成一本世界书")
        self.btn_ai_book.clicked.connect(self.ai_book)
        tool_row.addWidget(self.btn_meme)
        tool_row.addWidget(self.btn_new)
        tool_row.addWidget(self.btn_refresh)
        tool_row.addWidget(self.btn_del)
        tool_row.addWidget(self.btn_ai_book)
        tool_row.addStretch(1)
        self.btn_close = QPushButton("关闭")
        self.btn_close.setObjectName("ghost")
        self.btn_close.clicked.connect(self.accept)
        self.btn_save = QPushButton("保存")
        self.btn_save.setObjectName("primary")
        self.btn_save.setFixedSize(96, 36)
        self.btn_save.clicked.connect(self.save_book)
        tool_row.addWidget(self.btn_close)
        tool_row.addWidget(self.btn_save)
        right.addLayout(tool_row)

        self.refresh_list()
        if self.list_w.count():
            self.list_w.setCurrentRow(0)
            self.on_select(self.list_w.item(0))

    # ---------------- 表格 <-> 数据

    def _set_rows(self, rows):
        self._loading = True
        try:
            self.table.setRowCount(0)
            for key, val in rows:
                self._append_row(key, val)
        finally:
            self._loading = False
        self.table.resizeRowsToContents()
        for r in range(self.table.rowCount()):
            if self.table.rowHeight(r) > 84:
                self.table.setRowHeight(r, 84)
        self._update_count()

    def _append_row(self, key="", val=""):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self._set_row_values(r, key, val)

    def _rows(self):
        rows = []
        for r in range(self.table.rowCount()):
            k = self.table.item(r, 0)
            v = self.table.item(r, 1)
            rows.append(((k.text() if k else ""), (v.text() if v else "")))
        return rows

    def _update_count(self, extra=""):
        n = self.table.rowCount()
        text = "共 %d 条词条" % n
        if n == 0 and not extra:
            text += "  ·  点「＋ 加词条」开始写"
        if extra:
            text += "  ·  " + extra
        self.row_count_label.setText(text)

    def _load_into_widgets(self, data, name=None):
        self._current = name or (data.get("name") if isinstance(data, dict) else None)
        self.name_edit.setText((data.get("name") if isinstance(data, dict) else "") or "")
        self.desc_edit.setPlainText((data.get("description") if isinstance(data, dict) else "") or "")
        self._set_rows(engine.lorebook_rows(data))
        self.editor.setPlainText(self._json.dumps(data, ensure_ascii=False, indent=2))
        try:
            self.apply_check.setChecked(
                bool(self._current) and self._current in (load_config().get("selected_lorebooks") or [])
            )
        except Exception:
            pass

    def add_row(self):
        self._append_row("", "")
        self._update_count()
        r = self.table.rowCount() - 1
        self.table.setCurrentCell(r, 0)
        self.table.editItem(self.table.item(r, 0))

    def del_rows(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        if not rows:
            QMessageBox.information(self, "提示", "先在表格里选中要删除的行")
            return
        for r in rows:
            self.table.removeRow(r)
        self._update_count()

    def move_row(self, delta):
        r = self.table.currentRow()
        if r < 0:
            QMessageBox.information(self, "提示", "先选中一行再移动")
            return
        target = r + delta
        if not (0 <= target < self.table.rowCount()):
            return
        k1, v1 = self._row_values(r)
        k2, v2 = self._row_values(target)
        self._set_row_values(r, k2, v2)
        self._set_row_values(target, k1, v1)
        self.table.setCurrentCell(target, 0)

    def _row_values(self, r):
        k = self.table.item(r, 0)
        v = self.table.item(r, 1)
        return (k.text() if k else ""), (v.text() if v else "")

    def _set_row_values(self, r, key, val):
        for col, text in ((0, key), (1, val)):
            item = QTableWidgetItem(str(text))
            item.setToolTip(str(text))
            self.table.setItem(r, col, item)

    def on_tab_changed(self, index):
        if self._loading:
            return
        if index == 1:
            data = engine.lorebook_from_rows(
                self._rows(), self.name_edit.text(), self.desc_edit.toPlainText()
            )
            self.editor.setPlainText(self._json.dumps(data, ensure_ascii=False, indent=2))
        else:
            try:
                data = self._json.loads(self.editor.toPlainText() or "{}")
            except Exception as e:
                QMessageBox.warning(self, "JSON 解析失败", "先修好 JSON 再切回表格：\n%s" % e)
                self.tabs.blockSignals(True)
                self.tabs.setCurrentIndex(1)
                self.tabs.blockSignals(False)
                return
            if not isinstance(data, dict):
                QMessageBox.warning(self, "格式不对", "最外层应该是一个对象 {}")
                return
            self.name_edit.setText(str(data.get("name") or self._current or ""))
            self.desc_edit.setPlainText(str(data.get("description") or ""))
            self._set_rows(engine.lorebook_rows(data))

    # ---------------- 列表

    def refresh_list(self):
        self.list_w.clear()
        try:
            for bn in engine.list_lorebooks():
                self.list_w.addItem(bn)
        except Exception:
            pass

    def on_select(self, item):
        name = item.text()
        try:
            data = engine.load_lorebook(name)
        except Exception:
            data = {"name": name, "description": "", "terms": {}}
        self._load_into_widgets(data, name)

    # ---------------- 保存 / 新建 / 删除

    def save_book(self):
        try:
            rows = self._rows()
            name = self.name_edit.text().strip() or self._current or "默认"
            data = engine.lorebook_from_rows(rows, name, self.desc_edit.toPlainText())
            if not data["terms"]:
                ok = QMessageBox.question(
                    self, "还没写词条", "这本书一条词条都没有，仍然保存吗？"
                )
                if ok != QMessageBox.Yes:
                    return
            old_name = self._current
            if not engine.save_lorebook(data):
                QMessageBox.warning(self, "失败", "保存世界书失败")
                return

            cfg = load_config()
            sel = list(cfg.get("selected_lorebooks") or [])
            if old_name and old_name != name and old_name in sel:
                sel.remove(old_name)
            if self.apply_check.isChecked():
                if name not in sel:
                    sel.append(name)
            else:
                if name in sel:
                    sel.remove(name)
            cfg["selected_lorebooks"] = sel
            save_config(cfg)

            self._current = name
            self.refresh_list()
            self._update_count("已保存")
            QMessageBox.information(self, "完成", "已保存《%s》，共 %d 条词条" % (name, len(data["terms"])))
        except Exception as e:
            QMessageBox.warning(self, "保存失败", str(e))

    def new_book(self):
        text, ok = QInputDialog.getText(self, "新建世界书", "请输入新世界书名称：")
        if not (ok and text.strip()):
            return
        name = text.strip()
        data = {"name": name, "description": "", "terms": {}}
        if not engine.save_lorebook(data):
            QMessageBox.warning(self, "失败", "创建失败")
            return
        self.refresh_list()
        items = self.list_w.findItems(name, Qt.MatchExactly)
        if items:
            self.list_w.setCurrentItem(items[0])
        self._load_into_widgets(data, name)

    def delete_book(self):
        item = self.list_w.currentItem()
        if item is None:
            QMessageBox.warning(self, "提示", "请先在左边选择要删除的世界书")
            return
        name = item.text()
        if name == "默认":
            QMessageBox.warning(self, "提示", "默认世界书不可删除")
            return
        if QMessageBox.question(self, "确认", "确定删除《%s》？删了就找不回来了" % name) != QMessageBox.Yes:
            return
        if engine.delete_lorebook(name):
            cfg = load_config()
            sel = list(cfg.get("selected_lorebooks") or [])
            if name in sel:
                sel.remove(name)
            cfg["selected_lorebooks"] = sel
            save_config(cfg)
            self.refresh_list()
            self._current = None
            self.name_edit.clear()
            self.desc_edit.clear()
            self._set_rows([])
            self.editor.clear()
            QMessageBox.information(self, "完成", "已删除《%s》" % name)

    # ---------------- AI

    def ai_book(self):
        """AI 自动编书：输入主题，联网搜索收集资料，自动生成并保存一本新世界书。"""
        topic, ok = QInputDialog.getText(
            self, "AI 编书", "请输入主题（例如：王者荣耀 孙尚香、明日方舟 世界观、某主播的梗）"
        )
        if not ok or not topic.strip():
            return
        topic = topic.strip()
        book_name, ok2 = QInputDialog.getText(
            self, "AI 编书", "给这本世界书起个名字（留空则使用主题名）：", text=topic
        )
        book_name = (book_name.strip() if ok2 and book_name.strip() else topic)

        self.btn_ai_book.setEnabled(False)
        self.btn_ai_book.setText("编书中…")
        worker = Worker(
            lambda: engine.auto_write_lorebook_from_topic(topic, book_name=book_name),
            parent=self,
        )
        worker.done.connect(lambda result: self._on_ai_book_done(book_name, result))
        self._workers.append(worker)
        worker.start()

    def _on_ai_book_done(self, book_name, result):
        self.btn_ai_book.setEnabled(True)
        self.btn_ai_book.setText("AI 编书")
        if isinstance(result, dict) and result.get("__worker_error__"):
            QMessageBox.warning(self, "AI 编书失败", result["__worker_error__"])
            return
        if not isinstance(result, dict) or result.get("error"):
            QMessageBox.warning(
                self, "AI 编书失败",
                (result if isinstance(result, dict) else {}).get("error", "未知错误"),
            )
            return

        name = result.get("name") or book_name
        self.refresh_list()
        items = self.list_w.findItems(name, Qt.MatchExactly)
        if items:
            self.list_w.setCurrentItem(items[0])
        self._load_into_widgets(result, name)
        QMessageBox.information(
            self, "AI 编书",
            "已生成《%s》，共 %d 条词条。\n可以直接在表格里改，改完点保存。" % (name, len(result.get("terms") or {})),
        )

    def lookup_meme(self):
        """联网查梗：搜索某个梗/黑话的含义，只读展示，可复制进知识包。"""
        word, ok = QInputDialog.getText(self, "联网查梗", "要查的词（梗 / 黑话 / 角色名）：")
        if not ok or not word.strip():
            return
        word = word.strip()
        self.btn_meme.setEnabled(False)
        self.btn_meme.setText("查询中…")
        worker = Worker(lambda: engine.web_search(word, max_results=5), parent=self)
        worker.done.connect(lambda results: self._on_meme_results(word, results))
        self._workers.append(worker)
        worker.start()

    def _on_meme_results(self, word, results):
        self.btn_meme.setEnabled(True)
        self.btn_meme.setText("联网查梗")
        if isinstance(results, dict) and results.get("__worker_error__"):
            results = [{"title": "查询失败", "body": results["__worker_error__"], "href": ""}]

        lines = []
        for i, r in enumerate(results or [], 1):
            if not isinstance(r, dict):
                lines.append("%d. %s" % (i, r))
                continue
            title = (r.get("title") or "").strip()
            body = (r.get("body") or "").strip()
            href = (r.get("href") or "").strip()
            lines.append("%d. %s\n%s\n%s" % (i, title, body, href))
        text = "\n\n".join(lines) if lines else "没有搜到相关内容（检查网络或换个关键词）"

        dlg = QDialog(self)
        dlg.setWindowTitle("查梗结果：" + word)
        dlg.resize(600, 480)
        lay = QVBoxLayout(dlg)
        view = QTextEdit()
        view.setReadOnly(True)
        view.setPlainText(text)
        lay.addWidget(view)
        btn_ok = QPushButton("关闭")
        btn_ok.clicked.connect(dlg.accept)
        lay.addWidget(btn_ok)
        dlg.exec_()
