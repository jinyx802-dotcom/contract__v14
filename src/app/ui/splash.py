from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget


class SplashScreen(QWidget):
    finished = Signal()

    def __init__(self, title: str):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setFixedSize(560, 280)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 34, 40, 34)
        layout.setSpacing(16)

        name = QLabel(title)
        name.setObjectName("splashTitle")
        name.setAlignment(Qt.AlignCenter)

        slogan = QLabel("本地离线 · 安全可靠 · 原始文件不留存")
        slogan.setObjectName("splashSlogan")
        slogan.setAlignment(Qt.AlignCenter)

        self.status = QLabel("正在初始化本地安全环境...")
        self.status.setAlignment(Qt.AlignCenter)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)

        layout.addStretch(1)
        layout.addWidget(name)
        layout.addWidget(slogan)
        layout.addWidget(self.status)
        layout.addWidget(self.progress)
        layout.addStretch(1)

        self.setStyleSheet(
            """
            QWidget { background: #F7F9FC; color: #172033; font-family: 'Microsoft YaHei', 'PingFang SC'; }
            #splashTitle { font-size: 26px; font-weight: 800; }
            #splashSlogan { font-size: 15px; color: #53657D; }
            QProgressBar { height: 8px; border: 0; background: #E2E8F0; border-radius: 4px; }
            QProgressBar::chunk { border-radius: 4px; background: #2563EB; }
            """
        )
        self._step = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(360)

    def _tick(self):
        steps = [
            (25, "正在初始化本地安全环境..."),
            (55, "正在加载脱敏规则库..."),
            (82, "正在检查本地数据库..."),
            (100, "正在进入工作台..."),
        ]
        value, text = steps[self._step]
        self.progress.setValue(value)
        self.status.setText(text)
        self._step += 1
        if self._step >= len(steps):
            self._timer.stop()
            QTimer.singleShot(300, self._finish)

    def _finish(self):
        self.close()
        self.finished.emit()
