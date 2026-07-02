from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from app.storage import (
    add_dictionary_item,
    delete_dictionary_items,
    export_dictionary_csv,
    list_dictionary,
    toggle_dictionary_items,
)


TYPES = ["公司名称", "公司简称", "人名", "手机号", "地址", "银行信息", "项目名称", "客户名称", "供应商名称", "内部代号", "其他"]
MODES = ["精确匹配", "包含匹配", "正则匹配"]


class DictionaryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("脱敏补充字典")
        self.resize(980, 620)
        self._ids: list[int] = []
        self._build_ui()
        self.reload()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        top = QHBoxLayout()
        self.term = QLineEdit()
        self.term.setPlaceholderText("输入敏感词，如公司简称、项目名、人名")
        self.type_box = QComboBox()
        self.type_box.addItems(TYPES)
        self.mode_box = QComboBox()
        self.mode_box.addItems(MODES)
        self.default_checked = QCheckBox("默认勾选")
        self.default_checked.setChecked(True)
        self.remark = QLineEdit()
        self.remark.setPlaceholderText("备注，可选")
        add = QPushButton("新增")
        add.clicked.connect(self.add_one)
        top.addWidget(QLabel("敏感词"))
        top.addWidget(self.term, 2)
        top.addWidget(self.type_box)
        top.addWidget(self.mode_box)
        top.addWidget(self.default_checked)
        top.addWidget(self.remark, 1)
        top.addWidget(add)
        layout.addLayout(top)

        import_box = QHBoxLayout()
        self.bulk_text = QPlainTextEdit()
        self.bulk_text.setPlaceholderText("批量粘贴，一行一个敏感词。例如：\n成都星河科技有限公司\n星河科技\n张三")
        self.bulk_text.setFixedHeight(92)
        bulk_btn = QPushButton("批量导入")
        bulk_btn.clicked.connect(self.bulk_import)
        export_btn = QPushButton("导出 CSV")
        export_btn.clicked.connect(self.export_csv)
        toggle_btn = QPushButton("启用/停用选中")
        toggle_btn.clicked.connect(self.toggle_selected)
        delete_btn = QPushButton("删除选中")
        delete_btn.clicked.connect(self.delete_selected)
        import_box.addWidget(self.bulk_text, 1)
        side = QVBoxLayout()
        side.addWidget(bulk_btn)
        side.addWidget(export_btn)
        side.addWidget(toggle_btn)
        side.addWidget(delete_btn)
        import_box.addLayout(side)
        layout.addLayout(import_box)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["ID", "敏感词", "类型", "匹配方式", "默认勾选", "启用", "备注"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.table, 1)

    def reload(self):
        self.table.setRowCount(0)
        self._ids.clear()
        for r in list_dictionary():
            row = self.table.rowCount()
            self.table.insertRow(row)
            self._ids.append(int(r["id"]))
            values = [
                str(r["id"]),
                r["term"],
                r["sensitive_type"],
                r["match_mode"],
                "是" if r["default_checked"] else "否",
                "是" if r["enabled"] else "否",
                r["remark"] or "",
            ]
            for col, val in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(val))

    def add_one(self):
        term = self.term.text().strip()
        if not term:
            QMessageBox.warning(self, "提示", "请先输入敏感词")
            return
        add_dictionary_item(
            term=term,
            sensitive_type=self.type_box.currentText(),
            match_mode=self.mode_box.currentText(),
            default_checked=self.default_checked.isChecked(),
            remark=self.remark.text().strip(),
        )
        self.term.clear()
        self.remark.clear()
        self.reload()

    def bulk_import(self):
        raw = self.bulk_text.toPlainText().strip()
        if not raw:
            QMessageBox.warning(self, "提示", "请先粘贴要导入的敏感词")
            return
        count = 0
        for line in raw.splitlines():
            term = line.strip().strip(",，")
            if not term:
                continue
            add_dictionary_item(
                term=term,
                sensitive_type=self.type_box.currentText(),
                match_mode=self.mode_box.currentText(),
                default_checked=self.default_checked.isChecked(),
                remark="批量导入",
            )
            count += 1
        self.bulk_text.clear()
        self.reload()
        QMessageBox.information(self, "导入完成", f"已导入 {count} 条。重复词条会自动忽略。")

    def _selected_ids(self) -> list[int]:
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        return [self._ids[r] for r in rows if 0 <= r < len(self._ids)]

    def toggle_selected(self):
        ids = self._selected_ids()
        if not ids:
            QMessageBox.warning(self, "提示", "请先选中字典行")
            return
        toggle_dictionary_items(ids)
        self.reload()

    def delete_selected(self):
        ids = self._selected_ids()
        if not ids:
            QMessageBox.warning(self, "提示", "请先选中字典行")
            return
        if QMessageBox.question(self, "确认删除", f"确定删除选中的 {len(ids)} 条字典吗？") == QMessageBox.Yes:
            delete_dictionary_items(ids)
            self.reload()

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "导出字典 CSV", "脱敏补充字典.csv", "CSV 文件 (*.csv)")
        if not path:
            return
        export_dictionary_csv(path)
        QMessageBox.information(self, "导出完成", f"已导出：{Path(path).name}")
