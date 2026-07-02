from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFileDialog, QFrame, QLabel, QVBoxLayout


class DropBox(QFrame):
    fileChanged = Signal(str)

    def __init__(self, label: str, file_filter: str):
        super().__init__()
        self.file_path: str | None = None
        self.file_filter = file_filter
        self.setAcceptDrops(True)
        self.setObjectName("dropBox")
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(8)
        self.title = QLabel(label)
        self.title.setObjectName("dropTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.tip = QLabel("拖入文件，或点击选择")
        self.tip.setObjectName("dropTip")
        self.tip.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title)
        layout.addWidget(self.tip)

    def mousePressEvent(self, event):
        path, _ = QFileDialog.getOpenFileName(self, "选择文件", "", self.file_filter)
        if path:
            self.set_file(path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            self.set_file(urls[0].toLocalFile())

    def set_file(self, path: str):
        self.file_path = path
        self.title.setText(Path(path).name)
        self.tip.setText(str(path))
        self.fileChanged.emit(path)
