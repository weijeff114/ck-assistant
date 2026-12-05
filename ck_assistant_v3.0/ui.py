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
                             QSystemTrayIcon, QMenu, QAction, QScrollArea)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QRectF, QEvent
from PyQt5.QtGui import QColor, QPainter, QPixmap, QPainterPath, QImage, QLinearGradient, QIcon, QFont
from engine import (load_config, save_config, DEFAULT_CONFIG, load_history, 
                    clear_history, clear_context, extract_style_from_sample)
from ui_worker import Worker

class BackgroundFrame(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.bg_image = ""
        self.setObjectName("container")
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
        if self.bg_image and os.path.exists(self.bg_image):
            pixmap = QPixmap(self.bg_image)
            if not pixmap.isNull():
                scaled_pix = pixmap.scaled(self.width(), self.height(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                painter.drawPixmap((self.width() - scaled_pix.width()) // 2, (self.height() - scaled_pix.height()) // 2, scaled_pix)
                painter.fillRect(rect, QColor(15, 15, 20, 210))
            else: self.draw_gradient(painter, rect)
        else: self.draw_gradient(painter, rect)
        painter.setPen(QColor(0, 200, 120, 40))
        painter.drawRoundedRect(rect, 24, 24)
    def draw_gradient(self, painter, rect):
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor(28, 28, 38, 250))
        gradient.setColorAt(1, QColor(18, 18, 24, 250))
        painter.fillRect(rect, gradient)

class ProfileDialog(QDialog):
    def __init__(self, session_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"设定对象：{session_name}")
        self.setFixedSize(400, 200)
        self.setStyleSheet("background-color: #1e1e24; color: #fff; font-size: 13px; border-radius: 10px;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        layout.addWidget(QLabel("请简述这个人是谁，以及你们的关系："))
        self.profile_input = QTextEdit()
        self.profile_input.setPlaceholderText("例如：女，25岁，女朋友，最近在减肥，情绪敏感；\n或者：男，45岁，直属领导，严肃古板，看重结果。")
        config = load_config()
        current_profile = config.get("session_profiles", {}).get(session_name, "")
        self.profile_input.setText(current_profile)
        self.profile_input.setStyleSheet("QTextEdit { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: #FFF; padding: 8px; }")
        layout.addWidget(self.profile_input)
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("保存")
        btn_save.setStyleSheet("background: #00E676; color: #000; padding: 8px; border-radius: 6px; font-weight: bold;")
        btn_save.clicked.connect(self.save_profile)
        btn_cancel = QPushButton("取消")
        btn_cancel.setStyleSheet("background: #333; color: #fff; padding: 8px; border-radius: 6px;")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
    def save_profile(self):
        self.accept()
from ui_settings import SettingsDialog


class CfWindow(QWidget):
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
        self.resize(580, 920)
        self.setWindowTitle("Cf 聊天助手 v3.1")
        main_outer_layout = QHBoxLayout(self)
        main_outer_layout.setContentsMargins(15, 15, 15, 15)
        main_outer_layout.setSpacing(10)
        self.container = BackgroundFrame()
        self.container.setStyleSheet("BackgroundFrame { background: transparent; }")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 180))
        self.container.setGraphicsEffect(shadow)
        self.inner_layout = QVBoxLayout(self.container)
        self.inner_layout.setContentsMargins(25, 20, 25, 20)
        self.inner_layout.setSpacing(10)
        top_bar1 = QHBoxLayout()
        self.title_bar = QLabel("💬  Cf v3.1")
        self.title_bar.setStyleSheet("color: #FFFFFF; font-size: 16px; font-weight: bold; background: transparent;")
        self.session_combo = QComboBox()
        config = load_config()
        for s in config.get("sessions", ["默认单聊"]):
            self.session_combo.addItem(s)
        self.session_combo.setCurrentText(config.get("current_session", "默认单聊"))
        self.session_combo.setStyleSheet("QComboBox { background: rgba(255,255,255,0.05); color: #FFD700; border: 1px solid rgba(255,215,0,0.3); border-radius: 8px; padding: 4px 10px; font-size: 12px; font-weight: bold; } QComboBox:hover { background: rgba(255,255,255,0.1); } QComboBox::drop-down { border: none; width: 20px; } QComboBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid #FFD700; margin-right: 5px; }")
        self.session_combo.currentIndexChanged.connect(self.change_session)
        self.btn_add_session = QPushButton("+")
        self.btn_add_session.setFixedSize(24, 24)
        self.btn_add_session.setCursor(Qt.PointingHandCursor)
        self.btn_add_session.setStyleSheet("QPushButton { background: rgba(255,215,0,0.1); border: 1px solid rgba(255,215,0,0.3); color: #FFD700; font-size: 14px; border-radius: 12px; } QPushButton:hover { background: rgba(255,215,0,0.3); }")
        self.btn_add_session.clicked.connect(self.add_session)
        self.btn_minimize = QPushButton("➖")
        self.btn_minimize.setFixedSize(28, 28)
        self.btn_minimize.setCursor(Qt.PointingHandCursor)
        self.btn_minimize.setStyleSheet("QPushButton { background: transparent; border: none; color: #888; font-size: 14px; font-weight: bold; } QPushButton:hover { color: #FFF; background-color: rgba(255,255,255,0.1); border-radius: 14px; }")
        self.btn_minimize.clicked.connect(self.showMinimized)
        self.btn_close = QPushButton("✖")
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setStyleSheet("QPushButton { background: transparent; border: none; color: #888; font-size: 14px; font-weight: bold; } QPushButton:hover { color: #FFF; background-color: rgba(255,82,82,0.5); border-radius: 14px; }")
        self.btn_close.clicked.connect(self.close)
        top_bar1.addWidget(self.title_bar)
        top_bar1.addStretch()
        top_bar1.addWidget(self.session_combo)
        top_bar1.addWidget(self.btn_add_session)
        top_bar1.addWidget(self.btn_minimize)
        top_bar1.addWidget(self.btn_close)
        self.inner_layout.addLayout(top_bar1)
        top_bar2 = QHBoxLayout()
        self.chat_mode_combo = QComboBox()
        self.chat_mode_combo.addItem("单聊", "single")
        self.chat_mode_combo.addItem("水群", "group")
        self.chat_mode_combo.setStyleSheet("QComboBox { background: rgba(255,255,255,0.05); color: #00BFFF; border: 1px solid rgba(0,150,255,0.3); border-radius: 8px; padding: 4px 10px; font-size: 12px; font-weight: bold; } QComboBox:hover { background: rgba(255,255,255,0.1); } QComboBox::drop-down { border: none; } QComboBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid #00BFFF; margin-right: 5px; }")
        self.chat_mode_combo.setCurrentIndex(0 if config.get("chat_mode") == "single" else 1)
        self.chat_mode_combo.currentIndexChanged.connect(self.change_chat_mode)
        self.provider_combo = QComboBox()
        self.provider_combo.setStyleSheet("QComboBox { background: rgba(255,255,255,0.05); color: #00E676; border: 1px solid rgba(0,200,120,0.3); border-radius: 8px; padding: 4px 10px; font-size: 12px; font-weight: bold; } QComboBox:hover { background: rgba(255,255,255,0.1); } QComboBox::drop-down { border: none; } QComboBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid #00E676; margin-right: 5px; }")
        self.provider_combo.currentIndexChanged.connect(self.change_provider)
        self.btn_profile = QPushButton("👤 对象设定")
        self.btn_profile.setFixedHeight(26)
        self.btn_profile.setCursor(Qt.PointingHandCursor)
        self.btn_profile.setStyleSheet("QPushButton { background: rgba(0,191,255,0.1); border: 1px solid rgba(0,191,255,0.3); color: #00BFFF; font-size: 12px; font-weight: bold; border-radius: 8px; padding: 0 10px; } QPushButton:hover { background: rgba(0,191,255,0.3); }")
        self.btn_profile.clicked.connect(self.edit_profile)
        self.btn_more = QPushButton("⋯")
        self.btn_more.setFixedSize(28, 28)
        self.btn_more.setCursor(Qt.PointingHandCursor)
        self.btn_more.setStyleSheet("QPushButton { background: transparent; border: none; color: #AAA; font-size: 18px; font-weight: bold; } QPushButton:hover { color: #FFF; background-color: rgba(255,255,255,0.1); border-radius: 14px; }")
        more_menu = QMenu(self)
        more_menu.setStyleSheet("QMenu { background-color: #26262e; color: #fff; border: 1px solid #444; border-radius: 8px; padding: 5px; } QMenu::item { padding: 8px 20px; border-radius: 4px; } QMenu::item:selected { background-color: #00E676; color: #000; }")
        action_history = QAction("📜 历史记录", self)
        action_history.triggered.connect(self.toggle_history)
        action_help = QAction("❓ 帮助与排错", self)
        action_help.triggered.connect(self.open_help)
        action_settings = QAction("⚙️ 设置", self)
        action_settings.triggered.connect(self.open_settings)
        action_clear_context = QAction("🧠 清空当前记忆", self)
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
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: rgba(255,255,255,0.06); max-height: 1px;")
        self.inner_layout.addWidget(line)
        self.image_preview = QLabel()
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setVisible(False)
        self.image_preview.setStyleSheet("QLabel { background: rgba(0,0,0,0.4); border-radius: 12px; border: 1px dashed rgba(0,200,120,0.6); }")
        self.image_preview.setFixedHeight(120)
        self.inner_layout.addWidget(self.image_preview)
        self.btn_clear_image = QPushButton("❌ 移除图片")
        self.btn_clear_image.setVisible(False)
        self.btn_clear_image.setCursor(Qt.PointingHandCursor)
        self.btn_clear_image.setStyleSheet("QPushButton { background: rgba(255,82,82,0.15); color: #FF5252; border: 1px solid rgba(255,82,82,0.4); border-radius: 6px; padding: 6px; font-size: 11px; } QPushButton:hover { background: rgba(255,82,82,0.3); }")
        self.btn_clear_image.clicked.connect(self.clear_image)
        self.inner_layout.addWidget(self.btn_clear_image)
        
        mood_layout = QHBoxLayout()
        self.mood_combo = QComboBox()
        self.mood_combo.setEditable(True)
        self.mood_combo.addItems(["平静", "开心", "烦躁", "委屈", "高冷", "敷衍", "发疯"])
        self.mood_combo.setStyleSheet("QComboBox { background: rgba(255,255,255,0.05); color: #FFD700; border: 1px solid rgba(255,215,0,0.3); border-radius: 8px; padding: 4px 10px; font-size: 12px; } QComboBox::drop-down { border: none; }")
        mood_label = QLabel("🎭 心情:")
        mood_label.setStyleSheet("color: #aaa; font-size: 12px;")
        self.btn_background = QPushButton("📖 前情提要")
        self.btn_background.setCursor(Qt.PointingHandCursor)
        self.btn_background.setStyleSheet("QPushButton { background: rgba(0,191,255,0.1); border: 1px solid rgba(0,191,255,0.3); color: #00BFFF; font-size: 12px; font-weight: bold; border-radius: 8px; padding: 5px 10px; } QPushButton:hover { background: rgba(0,191,255,0.3); }")
        self.btn_background.clicked.connect(self.edit_background)
        mood_layout.addWidget(mood_label)
        mood_layout.addWidget(self.mood_combo, stretch=1)
        mood_layout.addWidget(self.btn_background)
        self.inner_layout.addLayout(mood_layout)


        # ============ 【待办功能工具行】世界书 · 联网查梗 · 情景模拟 · 流式输出 ============
        tool_layout = QHBoxLayout()
        self.tool_label = QLabel("🧰 工具:")
        tool_layout.addWidget(self.tool_label)

        # 世界书（当前选中 + 管理按钮）
        try:
            from engine import list_lorebooks
            self.lorebook_combo = QComboBox()
            self.lorebook_combo.addItem("📚 不用世界书")
            for bn in list_lorebooks():
                self.lorebook_combo.addItem(bn)
        except Exception:
            self.lorebook_combo = QComboBox()
            self.lorebook_combo.addItem("📚 不用世界书")
        self.lorebook_combo.setStyleSheet(
            "QComboBox { background: rgba(230,180,50,0.08); color: #E6B432; border: 1px solid rgba(230,180,50,0.3); "
            "border-radius: 8px; padding: 4px 10px; font-size: 12px; } QComboBox::drop-down { border: none; }"
        )
        tool_layout.addWidget(self.lorebook_combo)

        self.btn_manage_lorebook = QPushButton("📚 管理")
        self.btn_manage_lorebook.setCursor(Qt.PointingHandCursor)
        self.btn_manage_lorebook.setStyleSheet(
            "QPushButton { background: rgba(230,180,50,0.1); color: #E6B432; border: 1px solid rgba(230,180,50,0.3); "
            "border-radius: 8px; padding: 4px 10px; font-size: 12px; } QPushButton:hover { background: rgba(230,180,50,0.25); }"
        )
        self.btn_manage_lorebook.clicked.connect(self.manage_lorebooks)
        tool_layout.addWidget(self.btn_manage_lorebook)

        # 联网查梗开关
        self.search_check = QCheckBox("🔍 联网查梗")
        self.search_check.setStyleSheet("QCheckBox { color: #00BFFF; font-size: 12px; }")
        tool_layout.addWidget(self.search_check)

        # 情景模拟下拉
        tool_layout.addWidget(QLabel("🎬 情景:"))
        self.scenario_combo = QComboBox()
        try:
            from engine import known_scenarios
            self.scenario_combo.addItem("关闭")
            for sc in known_scenarios():
                self.scenario_combo.addItem(sc)
        except Exception:
            self.scenario_combo.addItem("关闭")
        self.scenario_combo.setStyleSheet(
            "QComboBox { background: rgba(255,193,7,0.08); color: #FFC107; border: 1px solid rgba(255,193,7,0.3); "
            "border-radius: 8px; padding: 4px 10px; font-size: 12px; } QComboBox::drop-down { border: none; }"
        )
        tool_layout.addWidget(self.scenario_combo)

        # 流式输出：当前界面是「一次性出三个选项按钮」，没有增量渲染的位置，
        # 所以不提供这个开关（engine.stream_reply 留给以后做对话式界面时用）。

        tool_layout.addStretch()
        self.inner_layout.addLayout(tool_layout)

        self.input_box = QTextEdit()
        self.input_box.setPlaceholderText("📋 在此粘贴或输入聊天记录...\n(输入框为空时，按快捷键会直接读取剪贴板)")
        self.input_box.setMinimumHeight(config.get("input_height", 120))
        self.input_box.setStyleSheet("QTextEdit { background: rgba(0,0,0,0.2); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; color: #FFF; padding: 12px; font-size: 13px; font-family: 'Microsoft YaHei'; } QTextEdit:focus { border: 1px solid #00E676; background: rgba(0,0,0,0.3); }")
        self.inner_layout.addWidget(self.input_box)
        self.btn_analyze = QPushButton("🚀 开始分析")
        self.btn_analyze.setCursor(Qt.PointingHandCursor)
        self.btn_analyze.setStyleSheet("QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 230, 118, 0.8), stop:1 rgba(0, 191, 255, 0.8)); color: #000; border: none; border-radius: 10px; padding: 12px; font-size: 15px; font-weight: bold; } QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0, 230, 118, 1), stop:1 rgba(0, 191, 255, 1)); } QPushButton:pressed { background: rgba(0, 200, 120, 0.5); }")
        self.btn_analyze.clicked.connect(self.analyze_requested.emit)
        self.inner_layout.addWidget(self.btn_analyze)
        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setStyleSheet("background-color: rgba(255,255,255,0.06); max-height: 1px;")
        self.inner_layout.addWidget(line2)
        self.label_content = QLabel()
        self.label_content.setWordWrap(True)
        self.label_content.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.label_content.setStyleSheet("color: #E0E0E0; background: transparent;")
        self.label_content.setText("<div style='font-family: \"Microsoft YaHei\", sans-serif; color: #AAA; font-size: 13px; text-align: center; margin-top: 20px;'><p style='font-size: 40px; margin-bottom: 15px;'>👋</p><p style='font-size: 16px; color: #FFF; font-weight: bold;'>Cf 助手 v3.1 已就绪</p><p style='font-size: 12px; margin-top: 5px;'>支持心情注入、前情提要、截图分析</p></div>")
        self.inner_layout.addWidget(self.label_content)
        self.persona_label = QLabel()
        self.persona_label.setWordWrap(True)
        self.persona_label.setVisible(False)
        self.persona_label.setStyleSheet("color: #FFD700; font-size: 12px; background: rgba(255, 215, 0, 0.05); border: 1px solid rgba(255, 215, 0, 0.2); border-radius: 8px; padding: 10px; margin-top: 5px;")
        self.inner_layout.addWidget(self.persona_label)
        self.advice_label = QLabel()
        self.advice_label.setWordWrap(True)
        self.advice_label.setVisible(False)
        self.advice_label.setStyleSheet("color: #00BFFF; font-size: 13px; background: rgba(0, 191, 255, 0.08); border: 1px solid rgba(0, 191, 255, 0.3); border-radius: 8px; padding: 10px; margin-top: 5px; font-weight: bold;")
        self.inner_layout.addWidget(self.advice_label)
        
        self.replies_container_layout = QVBoxLayout()
        self.replies_container_layout.setSpacing(10)
        self.inner_layout.addLayout(self.replies_container_layout)

        self.btn_regen_all = QPushButton("🔄 全都重新生成")
        self.btn_regen_all.setVisible(False)
        self.btn_regen_all.setCursor(Qt.PointingHandCursor)
        self.btn_regen_all.setStyleSheet("QPushButton { background: rgba(255,193,7,0.1); border: 1px solid rgba(255,193,7,0.4); color: #FFC107; border-radius: 8px; padding: 10px; font-weight: bold; } QPushButton:hover { background: rgba(255,193,7,0.25); }")
        self.btn_regen_all.clicked.connect(self.on_regenerate_all)
        self.inner_layout.addWidget(self.btn_regen_all)

        self.inner_layout.addStretch()
        bottom_bar = QHBoxLayout()
        self.hint_label = QLabel("按 Esc 关闭 | 按住窗口拖动 | 右下角拉伸")
        self.hint_label.setStyleSheet("color: #555; font-size: 10px; background: transparent;")
        bottom_bar.addWidget(self.hint_label)
        bottom_bar.addStretch()
        self.sizegrip = QSizeGrip(self)
        self.sizegrip.setStyleSheet("QSizeGrip { background-color: rgba(0, 200, 120, 0.3); border-radius: 3px; width: 12px; height: 12px; } QSizeGrip:hover { background-color: rgba(0, 200, 120, 0.7); }")
        bottom_bar.addWidget(self.sizegrip, 0, Qt.AlignBottom | Qt.AlignRight)
        self.inner_layout.addLayout(bottom_bar)
        main_outer_layout.addWidget(self.container, stretch=1)
        self.history_panel = QFrame()
        self.history_panel.setVisible(False)
        self.history_panel.setFixedWidth(220)
        self.history_panel.setStyleSheet("QFrame { background: rgba(20, 20, 25, 0.95); border-radius: 20px; border: 1px solid rgba(255, 255, 255, 0.05); }")
        history_layout = QVBoxLayout(self.history_panel)
        history_layout.setContentsMargins(15, 15, 15, 15)
        self.title_his = QLabel("📜 历史记录")
        self.title_his.setStyleSheet("color: #FFF; font-size: 14px; font-weight: bold; padding-bottom: 5px; border-bottom: 1px solid #333;")
        history_layout.addWidget(self.title_his)
        self.history_list = QListWidget()
        self.history_list.setStyleSheet("""
            QListWidget { background: transparent; border: none; color: #CCC; font-size: 12px; }
            QListWidget::item { padding: 10px; border-bottom: 1px solid rgba(255,255,255,0.03); border-radius: 6px; }
            QListWidget::item:hover { background: rgba(255,255,255,0.05); }
            QListWidget::item:selected { background: rgba(0, 200, 120, 0.2); color: #00E676; }
            QScrollBar:vertical { border: none; background: transparent; width: 4px; }
            QScrollBar::handle:vertical { background: rgba(255,255,255,0.1); border-radius: 2px; }
        """)
        self.history_list.itemClicked.connect(self.load_history_item)
        history_layout.addWidget(self.history_list)
        btn_clear_hist = QPushButton("🗑️ 清空历史")
        btn_clear_hist.setStyleSheet("QPushButton { background: rgba(255,82,82,0.08); color: #FF5252; border: 1px solid rgba(255,82,82,0.2); border-radius: 8px; padding: 8px; font-size: 12px; } QPushButton:hover { background: rgba(255,82,82,0.2); }")
        btn_clear_hist.clicked.connect(self.clear_all_history)
        history_layout.addWidget(btn_clear_hist)
        main_outer_layout.addWidget(self.history_panel)
        self.apply_background(config.get("background_image", ""))
        self.refresh_provider_combo()

    def initTray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
        if os.path.exists(icon_path):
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
        self.show_status(f"✅ 已切换 API 配置：{config['current_provider']}")
    def edit_profile(self):
        session_name = self.session_combo.currentText()
        dialog = ProfileDialog(session_name, self)
        if dialog.exec_() == QDialog.Accepted:
            profile_text = dialog.profile_input.toPlainText().strip()
            config = load_config()
            config.setdefault("session_profiles", {})[session_name] = profile_text
            save_config(config)
            self.show_status(f"✅ 已更新【{session_name}】的对象简介")
    def edit_background(self):
        session_name = self.session_combo.currentText()
        config = load_config()
        current_bg = config.get("session_backgrounds", {}).get(session_name, "")
        dialog = QDialog(self)
        dialog.setWindowTitle(f"编辑【{session_name}】的前情提要")
        dialog.setFixedSize(450, 300)
        dialog.setStyleSheet("background-color: #1e1e24; color: #fff; font-size: 13px;")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addWidget(QLabel("在此简述之前发生过的相关事件："))
        bg_input = QTextEdit()
        bg_input.setPlainText(current_bg)
        bg_input.setPlaceholderText("例如：昨天她过生日，我因为加班忘记给她买礼物了。")
        bg_input.setStyleSheet("QTextEdit { background: rgba(0,0,0,0.2); border: 1px solid #333; border-radius: 8px; color: #FFF; padding: 10px; font-size: 13px; }")
        layout.addWidget(bg_input)
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("保存背景")
        btn_save.setStyleSheet("background: #00E676; color: #000; padding: 10px; border-radius: 8px; font-weight: bold;")
        btn_cancel = QPushButton("取消")
        btn_cancel.setStyleSheet("background: #333; color: #fff; padding: 10px; border-radius: 8px;")
        def save_bg():
            text = bg_input.toPlainText().strip()
            config.setdefault("session_backgrounds", {})[session_name] = text
            save_config(config)
            self.show_status(f"✅ 已保存【{session_name}】的前情提要")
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
        self.show_status("🖼️ 已读取剪贴板图片")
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
        self.show_status(f"✅ 已切换至会话：{session_name}")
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
            self.setMinimumWidth(800)
            self.resize(800, self.height())
            self.refresh_history_list()
        else:
            self.history_panel.setVisible(False)
            self.setMinimumWidth(460)
            self.resize(580, self.height())
    def refresh_history_list(self):
        self.history_list.clear()
        session_name = self.session_combo.currentText()
        records = load_history(session_name)
        for r in records:
            if not isinstance(r, dict):
                continue
            when = str(r.get("time") or "")
            preview = str(r.get("input") or r.get("full_input") or "")[:60]
            item = QListWidgetItem(f"🕒 {when}\n📝 {preview}")
            item.setData(Qt.UserRole, r)
            self.history_list.addItem(item)
    def load_history_item(self, item):
        record = item.data(Qt.UserRole)
        if record:
            self.input_box.setText(record.get("full_input", ""))
            self.update_data(record.get("result", {}))
            self.show_status("📜 已加载历史记录")
    def clear_all_history(self):
        reply = QMessageBox.question(self, "确认", "确定要清空当前会话的历史记录吗？", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            clear_history(self.session_combo.currentText())
            self.refresh_history_list()
            self.show_status("🗑️ 历史记录已清空")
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
        dialog.setFixedSize(520, 580)
        dialog.setStyleSheet("background-color: #1e1e24; color: #fff; font-size: 13px; border-radius: 12px;")
        layout = QVBoxLayout(dialog)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setStyleSheet("background: transparent; border: none; color: #E0E0E0; font-size: 13px; line-height: 1.6;")
        html_content = """
        <h3 style='color: #00E676;'>🚀 Cf 助手 v3.1 使用说明</h3>
        <p><b>🔑 核心快捷键：</b></p>
        <ul>
            <li><b>Ctrl+Shift+J</b>：优先分析输入框内容（含图片）；否则分析剪贴板内容</li>
            <li><b>Ctrl+Shift+S</b>：打开设置面板</li>
            <li><b>Ctrl+Shift+Q</b>：彻底退出 Cf 助手</li>
        </ul>
        <p><b>📚 世界书（知识包）：</b></p>
        <ul>
            <li>顶栏「书架」打开管理面板：列表 / JSON 编辑器 / 启用勾选</li>
            <li><b>AI 编书</b>：给个主题，自动联网找资料并生成一本知识包</li>
            <li><b>联网查梗</b>：查某个黑话的意思，结果可复制进知识包</li>
        </ul>
        <p><b>🎭 v3.0 核心升级：</b></p>
        <ul>
            <li>主界面新增“🎭 心情”下拉框，AI 将结合你的心情生成更鲜活的回复。</li>
            <li>新增“📖 前情提要”按钮，可手动补充对话背景，避免 AI 答非所问。</li>
            <li>新增“军师提问”机制，AI 不懂时会主动弹窗向你求助。</li>
            <li>新增“不满意重写”按钮，可以指导 AI 重新生成选项。</li>
        </ul>
        """
        browser.setHtml(html_content)
        layout.addWidget(browser)
        btn_close = QPushButton("我知道了")
        btn_close.setStyleSheet("background-color: #00E676; color: #000; padding: 10px; border-radius: 8px; font-weight: bold;")
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)
        dialog.exec_()
    def apply_background(self, img_path):
        self.container.set_bg_image(img_path)
    def change_chat_mode(self, index):
        config = load_config()
        config["chat_mode"] = self.chat_mode_combo.itemData(index)
        save_config(config)
        mode_name = "单聊（一对一）" if config["chat_mode"] == "single" else "水群模式（多人）"
        self.show_status(f"✅ 已切换至：{mode_name}")
    def show_status(self, text, is_error=False):
        color = "#FF5252" if is_error else "#00E676"
        self.hint_label.setText(text)
        self.hint_label.setStyleSheet(f"color: {color}; font-size: 10px; background: transparent;")
        QTimer.singleShot(3000, lambda: self.hint_label.setText("按 Esc 关闭 | 按住窗口拖动 | 右下角拉伸"))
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
            self.input_box.setMinimumHeight(config.get("input_height", 120))
            self.apply_background(config.get("background_image", ""))
            self.refresh_provider_combo()
            self.show_status("✅ 配置已保存")
    def _copy_reply(self, btn):
        QApplication.clipboard().setText(btn.property("reply_text"))
        original_text = btn.text()
        btn.setText("✅ 已复制到剪贴板！")
        QTimer.singleShot(1200, lambda: btn.setText(original_text))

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
            persona_html = "<b>🕵️ 群友透视：</b><br>"
            for name, trait in persona_analysis.items(): persona_html += f"• <b>{name}</b>：{trait}<br>"
            self.persona_label.setText(persona_html)
            self.persona_label.setVisible(True)
        else:
            self.persona_label.setVisible(False)
        if action_advice and action_advice.strip() and action_advice.strip() != "无":
            self.advice_label.setText(f"💡 行动建议：{action_advice}")
            self.advice_label.setVisible(True)
        else:
            self.advice_label.setVisible(False)
        surface_html = "".join([f"• {k}：{v}%" for k, v in surface_probs.items()]) if surface_probs else "• 计算中..."
        deep_html = "".join([f"• {k}：{v}%" for k, v in deep_intents.items()]) if deep_intents else "• 分析中..."
        if isinstance(affinity, (int, float)):
            a_color = "#00E676" if affinity >= 80 else ("#FFD700" if affinity >= 40 else "#FF5252")
            a_text = f"{affinity} / 100"
        else:
            a_color = "#FF69B4"
            a_text = str(affinity)
        html = f"""<div style='font-family: "Microsoft YaHei", sans-serif; font-size: 13px; line-height: 1.8;'><p style='margin: 0 0 6px 0; color: #888; font-size: 11px;'>📋 局势/表层分析</p><p style='margin: 0 0 6px 0; color: #FFF; font-weight: bold;'>{surface}</p><p style='margin: 0 0 14px 0; color: #AAA; font-size: 12px;'>{surface_html}</p><p style='margin: 0 0 6px 0; color: #888; font-size: 11px;'>🧠 真实意图</p><p style='margin: 0 0 14px 0; color: #AAA; font-size: 12px;'>{deep_html}</p><p style='margin: 0 0 6px 0; color: {a_color}; font-weight: bold;'>❤️ 好感度：{a_text}</p><p style='margin: 0 0 6px 0; color: #FFD700; font-weight: bold;'>⚠️ 危险等级：{danger} / 10</p><p style='margin: 0; color: #00BFFF;'>🎯 最佳动作：{action}</p></div>"""
        self.label_content.setText(html)
        
        self.clear_reply_buttons()
        
        replies = data.get("replies", [])
        for i, r in enumerate(replies):
            style = r.get('style', '建议')
            text = r.get('text', '')
            prediction = r.get('prediction', '')
            
            row_layout = QHBoxLayout()
            row_layout.setSpacing(8)
            
            btn = QPushButton()
            btn.setCursor(Qt.PointingHandCursor)
            
            if style == "冒犯型":
                btn.setStyleSheet("QPushButton { background-color: rgba(255, 50, 50, 0.15); color: #FF5252; border: 1px solid rgba(255, 50, 50, 0.6); border-radius: 12px; padding: 12px 16px; font-size: 13px; text-align: left; font-weight: bold; } QPushButton:hover { background-color: rgba(255, 50, 50, 0.3); border-color: #FF5252; }")
                display_text = f"💀 [终极冒犯·易被封号] [{style}] {text}"
            elif style in ["发疯型", "更疯型"]:
                btn.setStyleSheet("QPushButton { background-color: rgba(156, 39, 176, 0.15); color: #CE93D8; border: 1px solid rgba(156, 39, 176, 0.4); border-radius: 12px; padding: 12px 16px; font-size: 13px; text-align: left; } QPushButton:hover { background-color: rgba(156, 39, 176, 0.3); border-color: #CE93D8; }")
                display_text = f"[{style}] {text}"
            else:
                btn.setStyleSheet("QPushButton { background-color: rgba(0, 200, 120, 0.15); color: #00E676; border: 1px solid rgba(0, 200, 120, 0.3); border-radius: 12px; padding: 12px 16px; font-size: 13px; text-align: left; } QPushButton:hover { background-color: rgba(0, 200, 120, 0.3); border-color: #00E676; }")
                display_text = f"[{style}] {text}"
                
            if prediction:
                display_text += f"\n⤷ 预测对方：{prediction}"
                
            btn.setText(display_text)
            btn.setProperty("reply_text", text)
            btn.clicked.connect(lambda checked, b=btn: self._copy_reply(b))
            row_layout.addWidget(btn, stretch=1)
            
            btn_bad = QPushButton("🔄")
            btn_bad.setFixedSize(40, 40)
            btn_bad.setCursor(Qt.PointingHandCursor)
            btn_bad.setToolTip("不满意，重写")
            btn_bad.setStyleSheet("QPushButton { background: rgba(255,193,7,0.1); border: 1px solid rgba(255,193,7,0.4); color: #FFC107; border-radius: 12px; font-size: 16px; } QPushButton:hover { background: rgba(255,193,7,0.3); }")
            btn_bad.clicked.connect(lambda checked, t=text: self.on_regenerate_single(t))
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
    """多世界书管理对话框：列出 / 载入 / 新建 / 保存 / 删除 / 应用启用。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        import json as _json
        self._json = _json
        self._current = None
        self._workers = []
        self.setWindowTitle("📚 多世界书管理")
        self.setModal(True)
        self.resize(520, 560)
        main = QVBoxLayout(self)
        main.setContentsMargins(15, 15, 15, 15)

        # 上部：知识包列表
        main.addWidget(QLabel("现有知识包："))
        self.list_w = QListWidget()
        self.list_w.itemClicked.connect(self.on_select)
        main.addWidget(self.list_w, stretch=1)

        # 中部：JSON 编辑器
        main.addWidget(QLabel("当前知识包内容（JSON 格式）："))
        self.editor = QTextEdit()
        self.editor.setPlaceholderText('{"name": "书名", "description": "简介", "terms": {"词条": "解释"}}')
        main.addWidget(self.editor, stretch=2)

        # 应用启用勾选
        self.apply_check = QCheckBox("✅ 作为当前会话启用（保存后立即生效）")
        main.addWidget(self.apply_check)

        # AI 工具行（联网查梗）
        ai_row = QHBoxLayout()
        self.btn_meme = QPushButton("🔍 联网查梗")
        self.btn_meme.setToolTip("联网搜索某个梗/黑话的含义，结果可复制进知识包")
        self.btn_meme.clicked.connect(self.lookup_meme)
        ai_row.addWidget(self.btn_meme)
        ai_row.addStretch(1)
        main.addLayout(ai_row)

        # 按钮行
        btn_row = QHBoxLayout()
        self.btn_refresh = QPushButton("🔄 刷新")
        self.btn_refresh.clicked.connect(self.refresh_list)
        self.btn_new = QPushButton("➕ 新建")
        self.btn_new.clicked.connect(self.new_book)
        self.btn_save = QPushButton("💾 保存")
        self.btn_save.clicked.connect(self.save_book)
        self.btn_del = QPushButton("🗑️ 删除")
        self.btn_del.clicked.connect(self.delete_book)
        self.btn_close = QPushButton("关闭")
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_refresh)
        btn_row.addWidget(self.btn_new)
        btn_row.addWidget(self.btn_save)
        btn_row.addWidget(self.btn_del)
        self.btn_ai_book = QPushButton("AI 编书")
        self.btn_ai_book.setToolTip("输入主题，AI 联网搜索并自动生成一本世界书")
        self.btn_ai_book.clicked.connect(self.ai_book)
        btn_row.addWidget(self.btn_ai_book)
        btn_row.addWidget(self.btn_close)
        main.addLayout(btn_row)

        self.refresh_list()

    def refresh_list(self):
        self.list_w.clear()
        try:
            from engine import list_lorebooks
            for bn in list_lorebooks():
                self.list_w.addItem(bn)
        except Exception:
            pass

    def on_select(self, item):
        name = item.text()
        try:
            from engine import load_lorebook
            data = load_lorebook(name)
            self.editor.setPlainText(self._json.dumps(data, ensure_ascii=False, indent=2))
            self._current = name
        except Exception:
            self.editor.setPlainText("")

    def save_book(self):
        try:
            from engine import save_lorebook
            text = self.editor.toPlainText()
            data = self._json.loads(text)
            name = data.get("name") or self._current or "默认"
            data["name"] = name
            if save_lorebook(data):
                self.refresh_list()
                if self.apply_check.isChecked():
                    cfg = load_config()
                    sel = cfg.get("selected_lorebooks", []) or []
                    if name not in sel:
                        sel.append(name)
                    cfg["selected_lorebooks"] = sel
                    save_config(cfg)
                QMessageBox.information(self, "完成", "✅ 已保存知识包")
            else:
                QMessageBox.warning(self, "失败", "保存知识包失败")
        except Exception as e:
            QMessageBox.warning(self, "格式错误", f"JSON 解析失败：{e}")

    def new_book(self):
        text, ok = QInputDialog.getText(self, "新建世界书", "请输入新知识包名称：")
        if ok and text.strip():
            name = text.strip()
            from engine import save_lorebook
            data = {"name": name, "description": "", "terms": {}}
            save_lorebook(data)
            self.refresh_list()
            self.editor.setPlainText(self._json.dumps(data, ensure_ascii=False, indent=2))
            self._current = name

    def delete_book(self):
        item = self.list_w.currentItem()
        if item is None:
            QMessageBox.warning(self, "提示", "请先在列表中选择要删除的知识包")
            return
        name = item.text()
        if name == "默认":
            QMessageBox.warning(self, "提示", "默认知识包不可删除")
            return
        from engine import delete_lorebook
        if delete_lorebook(name):
            cfg = load_config()
            sel = cfg.get("selected_lorebooks", []) or []
            if name in sel:
                sel.remove(name)
            cfg["selected_lorebooks"] = sel
            save_config(cfg)
            self.refresh_list()
            self.editor.clear()
            QMessageBox.information(self, "完成", f"✅ 已删除知识包《{name}》")

    def ai_book(self):
        """AI 自动编书：输入主题，联网搜索收集资料，自动生成并保存一本新世界书。

        耗时 1～2 分钟，放到子线程里跑，界面不冻结。
        """
        topic, ok = QInputDialog.getText(self,
            "AI 编书",
            "请输入主题（例如：王者荣耀 孙尚香、明日方舟 世界观、某主播的梗）")
        if not ok or not topic.strip():
            return
        topic = topic.strip()

        book_name, ok2 = QInputDialog.getText(self,
            "AI 编书",
            "给这本世界书起个名字（留空则使用主题名）：",
            text=topic)
        book_name = (book_name.strip() if ok2 and book_name.strip() else topic)

        from engine import auto_write_lorebook_from_topic
        self.btn_ai_book.setEnabled(False)
        self.btn_ai_book.setText("⏳ AI 编书中...")
        worker = Worker(
            lambda: auto_write_lorebook_from_topic(topic, book_name=book_name),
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
            QMessageBox.warning(self, "AI 编书失败",
                (result if isinstance(result, dict) else {}).get("error", "未知错误"))
            return

        name = result.get("name") or book_name
        if not self.list_w.findItems(name, Qt.MatchExactly):
            self.list_w.addItem(name)
        self.editor.setPlainText(self._json.dumps(result, ensure_ascii=False, indent=2))
        self._current = name
        self.refresh_list()
        QMessageBox.information(self, "AI 编书",
            "已生成世界书“" + name + "”并保存！\n内容已加载到编辑器，可继续编辑后保存。")

    def lookup_meme(self):
        """联网查梗：搜索某个梗/黑话的含义，只读展示，可复制进知识包。"""
        word, ok = QInputDialog.getText(self, "联网查梗",
            "要查的词（梗 / 黑话 / 角色名）：")
        if not ok or not word.strip():
            return
        word = word.strip()
        from engine import web_search
        self.btn_meme.setEnabled(False)
        self.btn_meme.setText("⏳ 查询中...")
        worker = Worker(lambda: web_search(word, max_results=5), parent=self)
        worker.done.connect(lambda results: self._on_meme_results(word, results))
        self._workers.append(worker)
        worker.start()

    def _on_meme_results(self, word, results):
        self.btn_meme.setEnabled(True)
        self.btn_meme.setText("🔍 联网查梗")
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
        dlg.setWindowTitle("📖 查梗结果：" + word)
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

