from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from app.storage import clear_history, connect, export_history_csv


class HistoryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("历史记录")
        self.resize(1120, 620)
        self._paths: list[str] = []
        self._build_ui()
        self.reload()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        btns = QHBoxLayout()
        refresh = QPushButton("刷新")
        refresh.clicked.connect(self.reload)
        open_folder = QPushButton("打开结果所在文件夹")
        open_folder.clicked.connect(self.open_selected_folder)
        export = QPushButton("导出历史 CSV")
        export.clicked.connect(self.export_csv)
        clear = QPushButton("清理历史")
        clear.clicked.connect(self.clear_all)
        btns.addWidget(refresh)
        btns.addWidget(open_folder)
        btns.addWidget(export)
        btns.addWidget(clear)
        btns.addStretch(1)
        layout.addLayout(btns)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(["时间", "操作", "原文件名", "数量", "状态", "结果路径", "Key 路径", "规则/算法", "文件hash"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table, 1)

    def reload(self):
        self.table.setRowCount(0)
        self._paths.clear()
        with connect() as conn:
            rows = conn.execute("SELECT * FROM job_history ORDER BY id DESC LIMIT 1000").fetchall()
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            result_path = r["result_file_path"] or ""
            self._paths.append(result_path)
            vals = [
                r["created_at"],
                r["operation_type"],
                r["original_filename"] or "",
                str(r["item_count"]),
                r["status"],
                result_path,
                r["key_file_path"] or "",
                f'{r["rule_version"] or ""}/{r["algorithm_version"] or ""}',
                (r["file_hash"] or "")[:16],
            ]
            for col, v in enumerate(vals):
                self.table.setItem(row, col, QTableWidgetItem(v))

    def selected_row(self) -> int | None:
        indexes = self.table.selectedIndexes()
        if not indexes:
            return None
        return indexes[0].row()

    def open_selected_folder(self):
        row = self.selected_row()
        if row is None or row >= len(self._paths) or not self._paths[row]:
            QMessageBox.warning(self, "提示", "请先选择一条有结果路径的记录")
            return
        folder = str(Path(self._paths[row]).parent)
        if sys.platform == "win32":
            os.startfile(folder)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", folder], check=False)
        else:
            subprocess.run(["xdg-open", folder], check=False)

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "导出历史 CSV", "脱敏历史记录.csv", "CSV 文件 (*.csv)")
        if not path:
            return
        export_history_csv(path)
        QMessageBox.information(self, "导出完成", f"已导出：{Path(path).name}")

    def clear_all(self):
        if QMessageBox.question(self, "确认清理", "确定清理全部历史记录吗？不会删除你已另存的结果文件。") == QMessageBox.Yes:
            clear_history()
            self.reload()
