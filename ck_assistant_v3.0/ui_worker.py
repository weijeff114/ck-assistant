# Cf 助手 / ck-assistant
# Copyright (c) 2026 Wei Qiguang (weijeff114)
# SPDX-License-Identifier: GPL-3.0-only
"""把耗时操作丢到子线程，避免 GUI 卡死。

用法::

    worker = Worker(lambda: slow_call(), parent=self)
    worker.done.connect(on_done)     # on_done(payload) 回到主线程执行
    self._workers.append(worker)     # 必须持有引用，否则线程对象被回收会崩
    worker.start()

函数抛异常时回调收到 ``{"__worker_error__": "错误信息"}``，不会静默 abort。
"""

from PyQt5.QtCore import QThread, pyqtSignal


class Worker(QThread):
    done = pyqtSignal(object)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            result = self._fn()
        except Exception as exc:  # 任何异常都要回到主线程处理
            result = {"__worker_error__": str(exc)}
        self.done.emit(result)
