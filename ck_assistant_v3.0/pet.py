# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""桌面悬浮小球（桌宠）。

一个常驻在最前的小圆球，里面是吉祥物的脸：
    · 拖动      移动位置，松手记住坐标（下次启动回到原处）
    · 单击      显示 / 收起主窗口
    · 双击      打开主窗口并把光标放进输入框
    · 右键      菜单：打开主窗口 / 用剪贴板分析 / 换个表情 / 隐藏小球 / 退出
    · 滚轮      调大小（0.75 ~ 1.5 倍）

它不碰任何业务逻辑：需要分析时发 `analyze_requested` 信号，由 main.py 去读剪贴板、跑分析。
"""

import math
import os

from PyQt5.QtCore import QPoint, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPixmap, QFont
from PyQt5.QtWidgets import QWidget, QLabel, QMenu, QAction, QApplication

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
BASE_SIZE = 108
BUBBLE_H = 30
MARGIN = 6


class PetWindow(QWidget):
    clicked = pyqtSignal()
    opened = pyqtSignal()
    analyze_requested = pyqtSignal()
    hidden = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, state_provider=None, scale=1.0, pos=None, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Cf 助手 · 单击开合主窗口，右键有更多")

        self._scale = max(0.75, min(1.5, float(scale or 1.0)))
        self._state = "idle"
        self._state_provider = state_provider
        self._pix = {}
        self._bubble = ""
        self._bubble_left = 0
        self._tip = QLabel(self)
        self._tip.setAlignment(Qt.AlignCenter)
        self._tip.setStyleSheet(
            'QLabel { font-family: "Microsoft YaHei", "Segoe UI", sans-serif;'
            ' background: rgba(28, 33, 44, 240); color: #E6E9EF;'
            ' border: 1px solid #2E3444; border-radius: 9px; padding: 3px 8px; font-size: 11px; }'
        )
        self._tip.hide()
        self._dragging = False
        self._drag_offset = QPoint()
        self._moved = False
        self._phase = 0.0
        self._busy = False

        self._load_pixmaps()
        self._apply_size()
        self._move_to(pos)

        self._anim = QTimer(self)
        self._anim.timeout.connect(self._tick)
        self._anim.start(70)

        self._state_timer = QTimer(self)
        self._state_timer.timeout.connect(self._sync_state)
        self._state_timer.start(500)

    # ---------------- 资源 / 尺寸

    def _load_pixmaps(self):
        for key, name in (
            ("idle", "mascot-anime.png"),
            ("think", "mascot-think.png"),
            ("happy", "mascot-happy.png"),
            ("sorry", "mascot-sorry.png"),
        ):
            path = os.path.join(ASSETS, name)
            pm = QPixmap(path) if os.path.exists(path) else QPixmap()
            if not pm.isNull():
                self._pix[key] = pm

    def _apply_size(self):
        side = int(BASE_SIZE * self._scale)
        self.resize(side, side + BUBBLE_H)

    # ---------------- 位置

    def _screens(self):
        try:
            return [s.availableGeometry() for s in QApplication.screens() if s]
        except Exception:
            return []

    def _best_area(self, x, y):
        areas = self._screens()
        if not areas:
            return None
        for a in areas:
            if a.contains(QPoint(int(x), int(y))):
                return a
        return areas[0]

    def _move_to(self, pos):
        """有存过的位置就恢复，但必须落在某块屏幕里，否则回到右下角。"""
        self._apply_size()
        x = y = None
        if pos and len(pos) == 2:
            try:
                cx, cy = int(pos[0]), int(pos[1])
            except Exception:
                cx = cy = None
            if cx is not None:
                hit = None
                for a in self._screens():
                    if a.contains(QPoint(cx + self.width() // 2, cy + self.height() // 2)):
                        hit = a
                        break
                if hit is not None:
                    x, y = cx, cy
        if x is None:
            area = self._screens()[0] if self._screens() else None
            if area is None:
                x, y = 100, 100
            else:
                x = area.right() - self.width() - 40
                y = area.bottom() - self.height() - 40
        area = self._best_area(x + self.width() // 2, y + self.height() // 2)
        if area is not None:
            x = max(area.left(), min(x, area.right() - self.width() + 1))
            y = max(area.top(), min(y, area.bottom() - self.height() + 1))
        self.move(int(x), int(y))

    def position(self):
        return [self.x(), self.y()]

    # ---------------- 状态

    def set_state(self, state):
        state = state or "idle"
        self._state = state if state in ("idle", "think", "happy", "sorry") else "idle"
        self._busy = state == "think"
        self.update()

    def _sync_state(self):
        if not self._state_provider:
            return
        try:
            st = self._state_provider()
        except Exception:
            return
        if st and st != self._state:
            self.set_state(st)

    def show_bubble(self, text, msec=2200):
        self._bubble = str(text or "")[:14]
        self._bubble_left = max(1, int(msec / 70))
        self._tip.setText(self._bubble)
        self._tip.adjustSize()
        self._tip.move(max(0, (self.width() - self._tip.width()) // 2), 2)
        self._tip.show()
        self._tip.raise_()
        self.update()

    # ---------------- 动画 / 绘制

    def _tick(self):
        self._phase += 0.16
        if self._bubble_left > 0:
            self._bubble_left -= 1
            if self._bubble_left == 0:
                self._bubble = ""
                self._tip.hide()
        if not self._dragging:
            self.update()

    def paintEvent(self, _event):
        side = self.width()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        bob = math.sin(self._phase) * 2.0 if not self._dragging else 0.0
        ball_h = max(20, self.height() - BUBBLE_H)
        radius = min(side, ball_h) / 2.0 - 3
        cx = side / 2.0
        cy = BUBBLE_H + ball_h / 2.0 + bob

        # 球体：深色底 + 蓝色描一圈，思考时描边变亮
        ring = QColor(91, 140, 255, 210) if self._busy else QColor(46, 53, 68, 235)
        p.setPen(ring)
        p.setBrush(QColor(20, 24, 33, 235))
        p.drawEllipse(QRectF(cx - radius, cy - radius, radius * 2, radius * 2))

        # 吉祥物脸
        pm = self._pix.get(self._state) or self._pix.get("idle")
        if pm is not None and not pm.isNull():
            # 只露出"头"，按圆裁切，避免肩膀和手机挤在球里
            clip = QPainterPath()
            clip.addEllipse(QRectF(cx - radius + 1, cy - radius + 1, (radius - 1) * 2, (radius - 1) * 2))
            p.save()
            p.setClipPath(clip)
            dpr = self.devicePixelRatioF() or 1.0
            inner = int(radius * 2.9 * dpr)
            scaled = pm.scaled(inner, inner, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            scaled.setDevicePixelRatio(dpr)
            p.drawPixmap(
                QPoint(int(cx - scaled.width() / dpr / 2), int(cy - scaled.height() / dpr * 0.44)),
                scaled,
            )
            p.restore()

        # 思考中的小圆点
        if self._busy:
            for i in range(3):
                alpha = 120 + int(110 * (math.sin(self._phase * 1.4 - i) + 1) / 2)
                p.setBrush(QColor(91, 140, 255, alpha))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QRectF(cx + radius * 0.42, cy + radius * 0.18 + i * 7, 4, 4))

    # ---------------- 交互

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._moved = False
            self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def _clamp(self, x, y):
        """把左上角限制在某块屏幕的可视范围内。"""
        area = self._best_area(x + self.width() // 2, y + self.height() // 2)
        if area is None:
            return int(x), int(y)
        x = max(area.left(), min(int(x), area.right() - self.width() + 1))
        y = max(area.top(), min(int(y), area.bottom() - self.height() + 1))
        return int(x), int(y)

    def mouseMoveEvent(self, event):
        if self._dragging and event.buttons() & Qt.LeftButton:
            target = event.globalPos() - self._drag_offset
            x, y = self._clamp(target.x(), target.y())
            if (x, y) != (self.x(), self.y()):
                self._moved = True
            self.move(x, y)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = False
            if not self._moved:
                self.clicked.emit()
            else:
                self._save_pos()
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._moved = True
            self.opened.emit()
            event.accept()

    def wheelEvent(self, event):
        step = 0.1 if event.angleDelta().y() > 0 else -0.1
        self._scale = max(0.75, min(1.5, self._scale + step))
        self._apply_size()
        self._save_scale()
        event.accept()

    def _save_pos(self):
        try:
            import engine_config

            cfg = engine_config.load_config()
            cfg["pet_pos"] = self.position()
            engine_config.save_config(cfg)
        except Exception:
            pass

    def _save_scale(self):
        try:
            import engine_config

            cfg = engine_config.load_config()
            cfg["pet_scale"] = round(self._scale, 2)
            engine_config.save_config(cfg)
        except Exception:
            pass

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_open = QAction("打开主窗口", self)
        act_open.triggered.connect(self.opened.emit)
        act_clip = QAction("用剪贴板内容分析", self)
        act_clip.triggered.connect(self.analyze_requested.emit)
        act_big = QAction("变大一点", self)
        act_big.triggered.connect(lambda: self._zoom(+0.1))
        act_small = QAction("变小一点", self)
        act_small.triggered.connect(lambda: self._zoom(-0.1))
        act_hide = QAction("隐藏小球", self)
        act_hide.triggered.connect(self.hidden.emit)
        act_quit = QAction("退出 Cf 助手", self)
        act_quit.triggered.connect(self.quit_requested.emit)

        menu.addAction(act_open)
        menu.addAction(act_clip)
        menu.addSeparator()
        menu.addAction(act_big)
        menu.addAction(act_small)
        menu.addSeparator()
        menu.addAction(act_hide)
        menu.addAction(act_quit)
        menu.exec_(event.globalPos())

    def _zoom(self, delta):
        self._scale = max(0.75, min(1.5, self._scale + delta))
        self._apply_size()
        self._save_scale()
