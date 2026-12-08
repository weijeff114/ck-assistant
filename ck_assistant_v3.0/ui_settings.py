# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only

import os
import sys
import base64
from PyQt5.QtWidgets import (QApplication, QDialog, QPushButton, QVBoxLayout,
                             QHBoxLayout, QFormLayout, QLineEdit, QComboBox,
                             QMessageBox, QTextEdit, QFileDialog, QTabWidget,
                             QLabel, QCheckBox, QSlider, QTableWidget,
                             QTableWidgetItem, QHeaderView, QScrollArea, QWidget,
                             QFrame, QListWidget, QAbstractItemView)
from PyQt5.QtCore import Qt
from engine import (load_config, save_config, DEFAULT_CONFIG, extract_style_from_sample,
                    probe_provider)
import theme
from theme import qss, hi_dpi_pixmap, restyle_all, set_font_scale

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cf 助手 v3.1 设置")
        self.setFixedSize(750, 850) # 窗口稍微加宽，方便查看
        self.setStyleSheet(qss())
        self.config = load_config()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        tabs = QTabWidget()
        tabs.setObjectName("settingsTabs")
        self.tabs = tabs
        
        provider_tab = QWidget()
        provider_layout = QHBoxLayout(provider_tab)
        provider_layout.setContentsMargins(20, 20, 20, 20)
        provider_layout.setSpacing(15)
        left_layout = QVBoxLayout()
        left_layout.setSpacing(10)
        left_layout.addWidget(QLabel("已保存的 API 配置："))
        self.provider_list = QListWidget()
        self.provider_list.setObjectName("boxed")
        self.provider_list.itemClicked.connect(self.on_provider_selected)
        left_layout.addWidget(self.provider_list)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        btn_add = QPushButton("+ 新增")
        btn_add.setObjectName("chip")
        btn_add.clicked.connect(self.add_provider)
        btn_del = QPushButton("- 删除")
        btn_del.setObjectName("danger")
        btn_del.clicked.connect(self.delete_provider)
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_del)
        left_layout.addLayout(btn_layout)
        provider_layout.addLayout(left_layout, stretch=1)
        
        right_layout = QFormLayout()
        right_layout.setSpacing(15)
        right_layout.setContentsMargins(10, 10, 10, 10)
        self.input_provider_name = QLineEdit()
        self.input_provider_base = QLineEdit()
        
        # 【新增】API Key 输入框，带有显示/隐藏按钮
        key_layout = QHBoxLayout()
        self.input_provider_key = QLineEdit()
        self.input_provider_key.setEchoMode(QLineEdit.Password)
        self.btn_toggle_key = QPushButton("👁️")
        self.btn_toggle_key.setFixedSize(30, 30)
        self.btn_toggle_key.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_key.setObjectName("ghost")
        self.btn_toggle_key.clicked.connect(self.toggle_key_visibility)
        key_layout.addWidget(self.input_provider_key)
        key_layout.addWidget(self.btn_toggle_key)
        
        self.input_provider_model = QLineEdit()
        right_layout.addRow("配置名称:", self.input_provider_name)
        right_layout.addRow("API 地址:", self.input_provider_base)
        right_layout.addRow("API Key:", key_layout)
        right_layout.addRow("模型名称:", self.input_provider_model)
        
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.btn_test_conn = QPushButton("测试连接")
        self.btn_test_conn.setObjectName("chip")
        self.btn_test_conn.setCursor(Qt.PointingHandCursor)
        self.btn_test_conn.setMinimumHeight(40)
        self.btn_test_conn.clicked.connect(self.test_connection)
        btn_save_provider = QPushButton("保存当前配置")
        btn_save_provider.setObjectName("primary")
        btn_save_provider.clicked.connect(self.save_provider)
        btn_row.addWidget(self.btn_test_conn)
        btn_row.addWidget(btn_save_provider, stretch=1)
        right_layout.addRow(btn_row)

        self.test_label = QLabel("")
        self.test_label.setWordWrap(True)
        self.test_label.setMinimumHeight(18)
        self.test_label.setObjectName("faint")
        right_layout.addRow(self.test_label)
        provider_layout.addLayout(right_layout, stretch=2)
        tabs.addTab(provider_tab, "API 配置管理")

        style_tab = QWidget()
        style_layout = QVBoxLayout(style_tab)
        style_layout.setContentsMargins(20, 20, 20, 20)
        style_layout.setSpacing(12)
        style_label1 = QLabel("① 我的历史发言样本（粘贴你以前发的消息）：")
        style_label1.setObjectName("panelTitle")
        style_layout.addWidget(style_label1)
        self.sample_input = QTextEdit()
        self.sample_input.setPlaceholderText("例如：\n今天好累啊~\n不想干活\n绝了，这老师又拖堂\n我直接原地起飞🚀")
        self.sample_input.setFixedHeight(120)
        style_layout.addWidget(self.sample_input)
        self.btn_extract_style = QPushButton("✨ 一键提取我的风格")
        self.btn_extract_style.setCursor(Qt.PointingHandCursor)
        self.btn_extract_style.setObjectName("primary")
        self.btn_extract_style.clicked.connect(self.do_extract_style)
        style_layout.addWidget(self.btn_extract_style)
        style_label2 = QLabel("② 提取出的风格（可手动修改）：")
        style_label2.setObjectName("panelTitle")
        style_layout.addWidget(style_label2)
        self.style_input = QTextEdit()
        self.style_input.setPlainText(self.config.get("personal_style", ""))
        self.style_input.setPlaceholderText("提取后的风格将在这里显示...")
        style_layout.addWidget(self.style_input)
        tabs.addTab(style_tab, "个人风格克隆")

        appearance_tab = QWidget()
        appearance_layout = QVBoxLayout(appearance_tab)
        appearance_layout.setContentsMargins(20, 20, 20, 20)
        appearance_layout.setSpacing(15)
        row_theme = QHBoxLayout()
        theme_label = QLabel("界面主题")
        theme_label.setObjectName("fieldLabel")
        self.theme_combo = QComboBox()
        for key in theme.THEME_ORDER:
            self.theme_combo.addItem(theme.THEMES[key]["label"], key)
        idx = self.theme_combo.findData(theme.theme_key(self.config.get("ui_theme", "midnight")))
        self.theme_combo.setCurrentIndex(max(0, idx))
        self.theme_combo.currentIndexChanged.connect(self.apply_theme_preview)
        row_theme.addWidget(theme_label)
        row_theme.addWidget(self.theme_combo, 1)

        bg_label2 = QLabel("默认背景")
        bg_label2.setObjectName("fieldLabel")
        self.bg_combo = QComboBox()
        for key in theme.bg_keys():
            self.bg_combo.addItem(theme.bg_label(key), key)
        idx2 = self.bg_combo.findData(str(self.config.get("bg_preset", "theme")))
        self.bg_combo.setCurrentIndex(max(0, idx2))
        self.bg_combo.currentIndexChanged.connect(self.apply_theme_preview)
        row_theme.addWidget(bg_label2)
        row_theme.addWidget(self.bg_combo, 1)
        appearance_layout.addLayout(row_theme)

        self.bg_label = QLabel(f"当前背景：{self.config.get('background_image') or '默认(无)'}")
        self.bg_label.setWordWrap(True)
        appearance_layout.addWidget(self.bg_label)
        btn_choose_bg = QPushButton("选择背景图片")
        btn_choose_bg.setObjectName("chip")
        btn_choose_bg.setCursor(Qt.PointingHandCursor)
        btn_choose_bg.clicked.connect(self.choose_bg)
        btn_clear_bg = QPushButton("清除背景")
        btn_clear_bg.setObjectName("danger")
        btn_clear_bg.setCursor(Qt.PointingHandCursor)
        btn_clear_bg.clicked.connect(self.clear_bg)
        row_bg = QHBoxLayout()
        row_bg.addWidget(btn_choose_bg)
        row_bg.addWidget(btn_clear_bg)
        row_bg.addStretch()
        appearance_layout.addLayout(row_bg)

        line = QFrame()
        line.setObjectName("divider")
        line.setFrameShape(QFrame.HLine)
        appearance_layout.addWidget(line)

        ui_title = QLabel("界面缩放（整个窗口和文字一起放大）")
        ui_title.setObjectName("panelTitle")
        appearance_layout.addWidget(ui_title)
        self.ui_scale_slider = QSlider(Qt.Horizontal)
        self.ui_scale_slider.setMinimum(100)
        self.ui_scale_slider.setMaximum(200)
        self.ui_scale_slider.setSingleStep(5)
        self.ui_scale_slider.setValue(int(round(float(self.config.get("ui_scale", 1.35)) * 100)))
        self.ui_scale_slider.valueChanged.connect(self.update_ui_scale_label)
        self.ui_scale_label = QLabel("")
        self.ui_scale_label.setObjectName("muted")
        row_ui = QHBoxLayout()
        row_ui.addWidget(self.ui_scale_slider, 1)
        row_ui.addWidget(self.ui_scale_label)
        appearance_layout.addLayout(row_ui)
        self.update_ui_scale_label(self.ui_scale_slider.value())
        hint_ui = QLabel("改完点「保存所有设置」再重启生效；小屏幕调太大窗口会超出屏幕。")
        hint_ui.setObjectName("faint")
        hint_ui.setWordWrap(True)
        appearance_layout.addWidget(hint_ui)
        btn_restart = QPushButton("立即重启")
        btn_restart.setObjectName("chip")
        btn_restart.setCursor(Qt.PointingHandCursor)
        btn_restart.clicked.connect(self.restart_app)
        appearance_layout.addWidget(btn_restart, 0, Qt.AlignLeft)

        font_title = QLabel("字号（只放大文字，拖动即时预览）")
        font_title.setObjectName("panelTitle")
        appearance_layout.addWidget(font_title)
        self.font_scale_slider = QSlider(Qt.Horizontal)
        self.font_scale_slider.setMinimum(85)
        self.font_scale_slider.setMaximum(140)
        self.font_scale_slider.setSingleStep(5)
        self.font_scale_slider.setValue(int(round(float(self.config.get("font_scale", 1.0)) * 100)))
        self.font_scale_slider.valueChanged.connect(self.update_font_scale_label)
        self.font_scale_slider.sliderReleased.connect(self.apply_font_scale)
        self.font_scale_label = QLabel("")
        self.font_scale_label.setObjectName("muted")
        row_font = QHBoxLayout()
        row_font.addWidget(self.font_scale_slider, 1)
        row_font.addWidget(self.font_scale_label)
        appearance_layout.addLayout(row_font)
        self.update_font_scale_label(self.font_scale_slider.value())

        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setStyleSheet("color: #262C38;")
        appearance_layout.addWidget(line2)

        pet_title = QLabel("桌面悬浮小球（桌宠）")
        pet_title.setObjectName("panelTitle")
        appearance_layout.addWidget(pet_title)
        self.pet_cb = QCheckBox("最小化窗口后显示悬浮小球（桌宠，单击开合窗口）")
        self.pet_cb.setChecked(bool(self.config.get("pet_enabled", True)))
        appearance_layout.addWidget(self.pet_cb)
        pet_row = QHBoxLayout()
        pet_row.addWidget(QLabel("小球大小"))
        self.pet_scale_slider = QSlider(Qt.Horizontal)
        self.pet_scale_slider.setMinimum(75)
        self.pet_scale_slider.setMaximum(150)
        self.pet_scale_slider.setSingleStep(5)
        self.pet_scale_slider.setValue(int(round(float(self.config.get("pet_scale", 1.0)) * 100)))
        self.pet_scale_slider.valueChanged.connect(self.update_pet_scale_label)
        self.pet_scale_label = QLabel("")
        self.pet_scale_label.setObjectName("muted")
        pet_row.addWidget(self.pet_scale_slider, 1)
        pet_row.addWidget(self.pet_scale_label)
        appearance_layout.addLayout(pet_row)
        self.update_pet_scale_label(self.pet_scale_slider.value())
        hint_pet = QLabel("勾上后最小化/隐藏主窗口，右下角才出现小球；点它把窗口叫回来。1 秒内生效，小球也能滚轮缩放。")
        hint_pet.setObjectName("faint")
        hint_pet.setWordWrap(True)
        appearance_layout.addWidget(hint_pet)
        appearance_layout.addStretch()
        tabs.addTab(appearance_tab, "外观设置")

        advanced_tab = QWidget()
        advanced_main_layout = QVBoxLayout(advanced_tab)
        advanced_main_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        advanced_layout = QFormLayout(scroll_content)
        advanced_layout.setContentsMargins(20, 20, 20, 20)
        advanced_layout.setSpacing(15)
        
        self.mad_cb = QCheckBox("允许生成【发疯型】回复")
        self.mad_cb.setChecked(self.config.get("enable_mad_style", True))
        advanced_layout.addRow(self.mad_cb)
        self.madder_cb = QCheckBox("允许生成【更疯型】回复")
        self.madder_cb.setChecked(self.config.get("enable_madder_style", True))
        advanced_layout.addRow(self.madder_cb)
        self.offend_cb = QCheckBox("允许生成【冒犯型】回复")
        self.offend_cb.setChecked(self.config.get("enable_offend_style", True))
        advanced_layout.addRow(self.offend_cb)
        self.unlimited_cb = QCheckBox("开启无限上下文记忆（Token消耗极大）")
        self.unlimited_cb.setChecked(self.config.get("unlimited_memory", False))
        advanced_layout.addRow(self.unlimited_cb)
        self.context_slider = QSlider(Qt.Horizontal)
        self.context_slider.setMinimum(0)
        self.context_slider.setMaximum(100)
        self.context_slider.setValue(self.config.get("context_length", 4))
        self.context_slider.setTickPosition(QSlider.TicksBelow)
        self.context_slider.setTickInterval(10)
        self.context_slider.valueChanged.connect(self.update_context_label)
        self.context_label = QLabel(f"当前记忆轮数：{self.config.get('context_length', 4)} 轮")
        self.context_label.setObjectName("muted")
        self.context_warn = QLabel("⚠️ 提示：超过 10 轮会消耗巨量 Token；如果勾选了“无限记忆”，此滑块设置将被忽略。")
        self.context_warn.setStyleSheet("color: #FF6B6B; font-size: 11px;")
        self.context_warn.setWordWrap(True)
        advanced_layout.addRow("上下文记忆:", self.context_label)
        advanced_layout.addRow(self.context_slider)
        advanced_layout.addRow(self.context_warn)
        self.input_height_slider = QSlider(Qt.Horizontal)
        self.input_height_slider.setMinimum(80)
        self.input_height_slider.setMaximum(400)
        self.input_height_slider.setSingleStep(10)
        self.input_height_slider.setValue(self.config.get("input_height", 120))
        self.input_height_slider.valueChanged.connect(self.update_input_height_label)
        self.input_height_label = QLabel(f"当前输入框高度：{self.config.get('input_height', 120)} px")
        self.input_height_label.setObjectName("muted")
        advanced_layout.addRow("输入框大小:", self.input_height_label)
        advanced_layout.addRow(self.input_height_slider)
        self.lorebook_smart_cb = QCheckBox("世界书只注入聊天里命中的词条（省 Token）")
        self.lorebook_smart_cb.setChecked(
            str(self.config.get("lorebook_mode", "smart")) != "full"
        )
        advanced_layout.addRow(self.lorebook_smart_cb)
        self.lorebook_chars_slider = QSlider(Qt.Horizontal)
        self.lorebook_chars_slider.setMinimum(200)
        self.lorebook_chars_slider.setMaximum(6000)
        self.lorebook_chars_slider.setSingleStep(100)
        self.lorebook_chars_slider.setValue(int(self.config.get("lorebook_max_chars", 1200)))
        self.lorebook_chars_slider.valueChanged.connect(self.update_lorebook_label)
        self.lorebook_chars_label = QLabel(
            "世界书最多注入：%d 字" % int(self.config.get("lorebook_max_chars", 1200))
        )
        self.lorebook_chars_label.setObjectName("muted")
        self.lorebook_tip = QLabel(
            "关掉上面那个勾就会把整本书塞进 prompt（老行为，更贵）。字数上限按字符算，中文约 1.5 字 / token。"
        )
        self.lorebook_tip.setObjectName("faint")
        self.lorebook_tip.setWordWrap(True)
        advanced_layout.addRow("世界书预算:", self.lorebook_chars_label)
        advanced_layout.addRow(self.lorebook_chars_slider)
        advanced_layout.addRow(self.lorebook_tip)

        scroll.setWidget(scroll_content)
        advanced_main_layout.addWidget(scroll)
        tabs.addTab(advanced_tab, "高级设置")
        
        session_tab = QWidget()
        session_layout = QVBoxLayout(session_tab)
        session_layout.setContentsMargins(20, 20, 20, 20)
        session_layout.setSpacing(10)
        session_layout.addWidget(QLabel("在这里为每个会话设定对象的简介："))
        self.session_table = QTableWidget()
        self.session_table.setColumnCount(2)
        self.session_table.setHorizontalHeaderLabels(["会话名称", "对象简介（性别、关系、性格等）"])
        self.session_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.session_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        session_profiles = self.config.get("session_profiles", {})
        sessions = self.config.get("sessions", ["默认单聊"])
        self.session_table.setRowCount(len(sessions))
        for i, s in enumerate(sessions):
            self.session_table.setItem(i, 0, QTableWidgetItem(s))
            self.session_table.setItem(i, 1, QTableWidgetItem(session_profiles.get(s, "未知，普通朋友，语气适中")))
        session_layout.addWidget(self.session_table)
        tabs.addTab(session_tab, "会话与角色")

        usage_tab = QWidget()
        usage_layout = QVBoxLayout(usage_tab)
        usage_layout.setContentsMargins(20, 20, 20, 20)
        usage_layout.setSpacing(12)
        self.usage_title = QLabel("Token 用量")
        self.usage_title.setObjectName("panelTitle")
        usage_layout.addWidget(self.usage_title)
        self.usage_summary = QLabel("—")
        self.usage_summary.setObjectName("muted")
        self.usage_summary.setWordWrap(True)
        usage_layout.addWidget(self.usage_summary)
        self.usage_table = QTableWidget(0, 5)
        self.usage_table.setHorizontalHeaderLabels(["时间", "模型", "输入", "输出", "会话"])
        self.usage_table.verticalHeader().setVisible(False)
        self.usage_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.usage_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.usage_table.horizontalHeader().setStretchLastSection(True)
        usage_layout.addWidget(self.usage_table, stretch=1)
        usage_row = QHBoxLayout()
        btn_usage_refresh = QPushButton("刷新")
        btn_usage_refresh.setObjectName("chip")
        btn_usage_refresh.setCursor(Qt.PointingHandCursor)
        btn_usage_refresh.clicked.connect(self.refresh_usage)
        btn_usage_clear = QPushButton("清空统计")
        btn_usage_clear.setObjectName("danger")
        btn_usage_clear.setCursor(Qt.PointingHandCursor)
        btn_usage_clear.clicked.connect(self.clear_usage)
        usage_row.addWidget(btn_usage_refresh)
        usage_row.addWidget(btn_usage_clear)
        usage_row.addStretch()
        usage_layout.addLayout(usage_row)
        tabs.addTab(usage_tab, "用量")
        self.refresh_usage()
        
        layout.addWidget(tabs)
        btn_save = QPushButton("保存所有设置")
        btn_save.setObjectName("primary")
        btn_save.clicked.connect(self.save)
        layout.addWidget(btn_save)
        self.refresh_provider_list()

    # 【核心修复】切换密码可见性
    def toggle_key_visibility(self):
        if self.input_provider_key.echoMode() == QLineEdit.Password:
            self.input_provider_key.setEchoMode(QLineEdit.Normal)
            self.btn_toggle_key.setStyleSheet("color: #5B8CFF; border: none; background: transparent; font-size: 14px;")
        else:
            self.input_provider_key.setEchoMode(QLineEdit.Password)
            self.btn_toggle_key.setStyleSheet("color: #8A92A3; border: none; background: transparent; font-size: 14px;")

    def update_input_height_label(self, value):
        self.input_height_label.setText(f"当前输入框高度：{value} px")
    def refresh_provider_list(self):
        self.provider_list.clear()
        providers = self.config.get("custom_providers", {})
        for name in providers: self.provider_list.addItem(name)
    def on_provider_selected(self, item):
        name = item.text()
        providers = self.config.get("custom_providers", {})
        if name in providers:
            cfg = providers[name]
            self.input_provider_name.setText(name)
            self.input_provider_base.setText(cfg.get("base_url", ""))
            self.input_provider_key.setText(cfg.get("api_key", ""))
            self.input_provider_model.setText(cfg.get("model", ""))
            # 切换配置时，默认重置为隐藏密码
            self.input_provider_key.setEchoMode(QLineEdit.Password)
        self.btn_toggle_key.setObjectName("ghost")
    def add_provider(self):
        self.input_provider_name.setText("新配置")
        self.input_provider_base.setText("")
        self.input_provider_key.setText("")
        self.input_provider_model.setText("")
        self.input_provider_name.setFocus()
    def delete_provider(self):
        name = self.input_provider_name.text().strip()
        if not name: return
        providers = self.config.get("custom_providers", {})
        if name in providers:
            if len(providers) <= 1:
                QMessageBox.warning(self, "提示", "至少需要保留一个 API 配置！")
                return
            reply = QMessageBox.question(self, "确认", f"确定要删除配置【{name}】吗？", QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                del providers[name]
                self.config["custom_providers"] = providers
                if self.config["current_provider"] == name:
                    self.config["current_provider"] = list(providers.keys())[0]
                save_config(self.config)
                self.refresh_provider_list()
                self.input_provider_name.clear()
                self.input_provider_base.clear()
                self.input_provider_key.clear()
                self.input_provider_model.clear()
    def save_provider(self):
        name = self.input_provider_name.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入配置名称！")
            return
        providers = self.config.get("custom_providers", {})
        providers[name] = {
            "base_url": self.input_provider_base.text().strip(),
            "api_key": self.input_provider_key.text().strip(),
            "model": self.input_provider_model.text().strip()
        }
        self.config["custom_providers"] = providers
        self.config["current_provider"] = name
        save_config(self.config)
        self.refresh_provider_list()
        QMessageBox.information(self, "成功", f"配置【{name}】已保存！")
    def do_extract_style(self):
        sample = self.sample_input.toPlainText().strip()
        if not sample:
            QMessageBox.warning(self, "提示", "请先粘贴你的历史发言样本！")
            return
        from ui_worker import Worker
        self.btn_extract_style.setText("⏳ 正在提取风格...")
        self.btn_extract_style.setEnabled(False)
        if not hasattr(self, "_workers"):
            self._workers = []
        worker = Worker(lambda: extract_style_from_sample(sample), parent=self)
        worker.done.connect(self._on_style_extracted)
        self._workers.append(worker)
        worker.start()

    def _on_style_extracted(self, result):
        self.btn_extract_style.setText("✨ 一键提取我的风格")
        self.btn_extract_style.setEnabled(True)
        if isinstance(result, dict) and result.get("__worker_error__"):
            QMessageBox.warning(self, "提取失败", result["__worker_error__"])
            return
        self.style_input.setPlainText(str(result or ""))
        QMessageBox.information(self, "成功", "风格提取完成！请点击下方的“保存所有设置”按钮生效。")
    # ---------------- 测试连接 ----------------
    def test_connection(self):
        """用当前表单里填的地址/Key/模型发一个最小请求，不保存也能测。"""
        url = self.input_provider_base.text().strip()
        key = self.input_provider_key.text().strip()
        model = self.input_provider_model.text().strip()
        if not url:
            self._set_test_result("先填 API 地址", False)
            return
        if not key:
            self._set_test_result("先填 API Key", False)
            return
        from ui_worker import Worker
        self.btn_test_conn.setEnabled(False)
        self.btn_test_conn.setText("测试中…")
        self._set_test_result("正在连接 %s …" % url, None)
        if not hasattr(self, "_workers"):
            self._workers = []
        worker = Worker(lambda: probe_provider(url, key, model), parent=self)
        worker.done.connect(self._on_test_done)
        self._workers.append(worker)
        worker.start()

    def _on_test_done(self, result):
        self.btn_test_conn.setEnabled(True)
        self.btn_test_conn.setText("测试连接")
        if isinstance(result, dict) and result.get("__worker_error__"):
            self._set_test_result("测试失败：%s" % result["__worker_error__"], False)
            return
        try:
            ok, msg = result
        except Exception:
            self._set_test_result(str(result), False)
            return
        self._set_test_result(msg, bool(ok))

    def _set_test_result(self, text, ok):
        self.test_label.setText(text)
        if ok is True:
            color = "#37C98B"
        elif ok is False:
            color = "#FF6B6B"
        else:
            color = "#8A92A3"
        self.test_label.setStyleSheet("color: %s;" % color)

    def update_lorebook_label(self, value):
        self.lorebook_chars_label.setText("世界书最多注入：%d 字" % int(value))

    def refresh_usage(self):
        try:
            import usage as usage_stats
        except Exception:
            return
        try:
            t = usage_stats.today()
            s7 = usage_stats.summary(7)
            self.usage_summary.setText(
                "今天：%s 输入 / %s 输出（%d 次）\n"
                "最近 7 天：%s 输入 / %s 输出（%d 次）\n"
                "累计：%s 输入 / %s 输出（%d 次，%d 天有记录）"
                % (
                    usage_stats.fmt(t.get("p")), usage_stats.fmt(t.get("c")), int(t.get("calls") or 0),
                    usage_stats.fmt(s7["prompt"]), usage_stats.fmt(s7["completion"]), s7["calls"],
                    usage_stats.fmt(s7["total_prompt"]), usage_stats.fmt(s7["total_completion"]),
                    s7["total_calls"], s7["days_active"],
                )
            )
            rows = usage_stats.recent(30)
            self.usage_table.setRowCount(len(rows))
            for r, item in enumerate(rows):
                vals = [
                    str(item.get("t", ""))[5:16],
                    str(item.get("m", "")),
                    usage_stats.fmt(item.get("p")),
                    usage_stats.fmt(item.get("c")),
                    str(item.get("s", "")),
                ]
                for c, v in enumerate(vals):
                    cell = QTableWidgetItem(v + (" ≈" if item.get("e") else ""))
                    self.usage_table.setItem(r, c, cell)
            self.usage_table.resizeColumnsToContents()
        except Exception:
            pass

    def clear_usage(self):
        try:
            import usage as usage_stats
        except Exception:
            return
        if QMessageBox.question(
            self, "确认", "清空 token 统计？（不影响聊天记录）"
        ) != QMessageBox.Yes:
            return
        usage_stats.clear()
        self.refresh_usage()

    def update_context_label(self, value):
        self.context_label.setText(f"当前记忆轮数：{value} 轮")
        self.context_label.setObjectName("muted")
    def apply_theme_preview(self):
        """下拉一变就预览：主题换样式表，背景换预设。"""
        try:
            key = self.theme_combo.currentData() or "midnight"
            theme.set_theme(key)
            restyle_all()
            win = self.parent()
            while win is not None and not hasattr(win, "container"):
                win = win.parent()
            if win is not None:
                win.apply_background(self.config.get("background_image", ""),
                                     self.bg_combo.currentData() or "theme")
        except Exception:
            pass

    def choose_bg(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "选择背景图片", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            self.config["background_image"] = file_path
            self.bg_label.setText(f"当前背景：{file_path}")
    def clear_bg(self):
        self.config["background_image"] = ""
        self.bg_label.setText("当前背景：默认（无）")
    def update_pet_scale_label(self, value):
        try:
            self.pet_scale_label.setText("当前 %.2f×" % (value / 100.0))
        except Exception:
            pass

    def update_ui_scale_label(self, value):
        self.ui_scale_label.setText("当前 %.2f×" % (value / 100.0))

    def update_font_scale_label(self, value):
        self.font_scale_label.setText("当前 %.2f×" % (value / 100.0))

    def apply_font_scale(self):
        set_font_scale(self.font_scale_slider.value() / 100.0)
        restyle_all()
        self.config["font_scale"] = self.font_scale_slider.value() / 100.0

    def restart_app(self):
        import subprocess

        try:
            self.save()
        except Exception:
            pass
        base = os.path.dirname(os.path.abspath(__file__))
        subprocess.Popen([sys.executable, os.path.join(base, "main.py")], cwd=base)
        QApplication.instance().quit()

    def save(self):
        self.config["context_length"] = self.context_slider.value()
        self.config["unlimited_memory"] = self.unlimited_cb.isChecked()
        self.config["enable_mad_style"] = self.mad_cb.isChecked()
        self.config["enable_madder_style"] = self.madder_cb.isChecked()
        self.config["enable_offend_style"] = self.offend_cb.isChecked()
        self.config["personal_style"] = self.style_input.toPlainText().strip()
        self.config["input_height"] = self.input_height_slider.value()
        self.config["lorebook_mode"] = "smart" if self.lorebook_smart_cb.isChecked() else "full"
        self.config["lorebook_max_chars"] = int(self.lorebook_chars_slider.value())
        self.config["ui_scale"] = self.ui_scale_slider.value() / 100.0
        try:
            self.config["pet_enabled"] = bool(self.pet_cb.isChecked())
            self.config["pet_scale"] = self.pet_scale_slider.value() / 100.0
        except Exception:
            pass
        self.config["font_scale"] = self.font_scale_slider.value() / 100.0
        self.config["ui_theme"] = self.theme_combo.currentData() or "midnight"
        self.config["bg_preset"] = self.bg_combo.currentData() or "theme"
        profiles = {}
        for row in range(self.session_table.rowCount()):
            s_name = self.session_table.item(row, 0).text()
            s_profile = self.session_table.item(row, 1).text()
            profiles[s_name] = s_profile
        self.config["session_profiles"] = profiles
        save_config(self.config)
        QMessageBox.information(self, "成功", "配置已保存！")
        self.accept()

