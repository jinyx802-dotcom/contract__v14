from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.config import ALGORITHM_VERSION, APP_DISPLAY_NAME, RULE_VERSION
from app.engine.key_crypto import KeyPasswordError
from app.engine.scanner import UnsupportedFileError, scan_file
from app.models import ScanSession, SensitiveCandidate
from app.services.job_service import mask_docx_job, redact_pdf_job, restore_docx_job
from app.storage import add_dictionary_item
from app.ui.dictionary_dialog import DictionaryDialog
from app.ui.drop_box import DropBox
from app.ui.history_dialog import HistoryDialog


class MainWindow(QMainWindow):
    def __init__(self, title: str = APP_DISPLAY_NAME):
        super().__init__()
        self.setWindowTitle(title)
        self.resize(1220, 780)
        self.docx_session: ScanSession | None = None
        self.pdf_session: ScanSession | None = None
        self._docx_checks: list[QCheckBox] = []
        self._pdf_checks: list[QCheckBox] = []
        self._build_ui(title)
        self._apply_style()

    def _build_ui(self, title: str):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 16, 18, 12)
        layout.setSpacing(12)

        header = QHBoxLayout()
        name_box = QVBoxLayout()
        name = QLabel(title)
        name.setObjectName("appTitle")
        slogan = QLabel("本地离线 · 安全可靠 · 原始文件不留存")
        slogan.setObjectName("slogan")
        name_box.addWidget(name)
        name_box.addWidget(slogan)
        header.addLayout(name_box)
        header.addStretch(1)
        self.btn_dict = QPushButton("脱敏补充字典")
        self.btn_history = QPushButton("历史记录")
        self.btn_dict.clicked.connect(self.open_dictionary)
        self.btn_history.clicked.connect(self.open_history)
        header.addWidget(self.btn_dict)
        header.addWidget(self.btn_history)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._mask_tab(), "一键脱敏")
        self.tabs.addTab(self._pdf_tab(), "PDF 单向脱敏")
        self.tabs.addTab(self._restore_tab(), "一键还原")
        layout.addWidget(self.tabs, 1)

        self.status = QLabel(f"就绪 · 当前为离线模式 · 规则版本 {RULE_VERSION} · 算法版本 {ALGORITHM_VERSION}")
        self.status.setObjectName("statusBar")
        layout.addWidget(self.status)

    def _mask_tab(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        top = QHBoxLayout()
        self.docx_drop = DropBox("选择或拖入 DOCX 文件", "Word 文件 (*.docx);;所有文件 (*.*)")
        top.addWidget(self.docx_drop, 2)

        right = QVBoxLayout()
        right.addWidget(QLabel("Key 密码"))
        self.docx_key_input = QLineEdit("123456")
        self.docx_key_input.setEchoMode(QLineEdit.Password)
        self.docx_key_input.setMinimumWidth(260)
        right.addWidget(self.docx_key_input)

        self.btn_docx_scan = QPushButton("开始识别")
        self.btn_docx_generate = QPushButton("生成脱敏文件 + Key")
        self.btn_docx_scan.clicked.connect(self.scan_docx)
        self.btn_docx_generate.clicked.connect(self.generate_docx)
        right.addWidget(self.btn_docx_scan)
        right.addWidget(self.btn_docx_generate)
        right.addWidget(self._qr_card())
        right.addStretch(1)
        top.addLayout(right, 1)
        outer.addLayout(top)

        self.docx_table = self._candidate_table()
        outer.addWidget(self.docx_table, 1)
        return page

    def _pdf_tab(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        info = QLabel("PDF 默认单向脱敏：文字型 PDF 使用真正 redaction，扫描件 OCR 后续增强。")
        info.setObjectName("tipText")
        outer.addWidget(info)
        top = QHBoxLayout()
        self.pdf_drop = DropBox("选择或拖入 PDF 文件", "PDF 文件 (*.pdf);;所有文件 (*.*)")
        top.addWidget(self.pdf_drop, 2)
        side = QVBoxLayout()
        self.btn_pdf_scan = QPushButton("开始识别")
        self.btn_pdf_generate = QPushButton("生成单向脱敏 PDF")
        self.btn_pdf_scan.clicked.connect(self.scan_pdf)
        self.btn_pdf_generate.clicked.connect(self.generate_pdf)
        side.addWidget(self.btn_pdf_scan)
        side.addWidget(self.btn_pdf_generate)
        side.addWidget(self._qr_card())
        side.addStretch(1)
        top.addLayout(side, 1)
        outer.addLayout(top)
        self.pdf_table = self._candidate_table()
        outer.addWidget(self.pdf_table, 1)
        return page

    def _restore_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        info = QLabel("一键还原：选择脱敏版 DOCX 与加密 Key 文件，输入同一个 Key 密码。")
        info.setObjectName("tipText")
        layout.addWidget(info)
        row = QHBoxLayout()
        self.restore_docx_drop = DropBox("选择或拖入脱敏版 DOCX", "Word 文件 (*.docx);;所有文件 (*.*)")
        self.restore_key_drop = DropBox("选择或拖入 .key 文件", "Key 文件 (*.key);;所有文件 (*.*)")
        row.addWidget(self.restore_docx_drop)
        row.addWidget(self.restore_key_drop)
        layout.addLayout(row)
        layout.addWidget(QLabel("Key 密码"))
        self.restore_key_input = QLineEdit("123456")
        self.restore_key_input.setEchoMode(QLineEdit.Password)
        self.restore_key_input.setMaximumWidth(360)
        layout.addWidget(self.restore_key_input)
        btn = QPushButton("开始还原")
        btn.clicked.connect(self.restore_docx)
        layout.addWidget(btn)
        layout.addStretch(1)
        return page

    def _candidate_table(self) -> QTableWidget:
        table = QTableWidget(0, 9)
        table.setHorizontalHeaderLabels(["勾选", "类型", "脱敏前", "脱敏后", "上下文", "来源", "置信度", "位置", "操作"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        return table

    def _qr_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("qrCard")
        layout = QVBoxLayout(card)
        title = QLabel("定制化开发")
        title.setObjectName("cardTitle")
        layout.addWidget(title)
        qr_label = QLabel()
        qr_label.setAlignment(Qt.AlignCenter)
        qr_path = Path(__file__).resolve().parents[1] / "assets" / "custom_dev_qr.png"
        if qr_path.exists():
            pix = QPixmap(str(qr_path)).scaled(128, 128, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            qr_label.setPixmap(pix)
        else:
            qr_label.setText("二维码位置\nassets/custom_dev_qr.png")
            qr_label.setObjectName("qrPlaceholder")
        layout.addWidget(qr_label)
        desc = QLabel("内部规则定制 / 私域部署支持")
        desc.setAlignment(Qt.AlignCenter)
        desc.setObjectName("tipText")
        layout.addWidget(desc)
        return card

    def _populate_table(self, table: QTableWidget, checks: list[QCheckBox], candidates: list[SensitiveCandidate]):
        table.setRowCount(0)
        checks.clear()
        for c in candidates:
            row = table.rowCount()
            table.insertRow(row)
            cb = QCheckBox()
            cb.setChecked(c.checked)
            cb.setStyleSheet("margin-left: 18px;")
            checks.append(cb)
            table.setCellWidget(row, 0, cb)
            values = [c.sensitive_type, c.original, c.masked, c.context, c.source, c.confidence, c.location_text()]
            for idx, val in enumerate(values, start=1):
                item = QTableWidgetItem(str(val))
                if idx in {1, 5, 6}:
                    item.setTextAlignment(Qt.AlignCenter)
                table.setItem(row, idx, item)
            add_btn = QPushButton("加入字典")
            add_btn.clicked.connect(lambda _checked=False, cand=c: self.add_candidate_to_dict(cand))
            table.setCellWidget(row, 8, add_btn)

    def _selected_candidates(self, session: ScanSession | None, checks: list[QCheckBox]) -> list[SensitiveCandidate]:
        if session is None:
            return []
        selected: list[SensitiveCandidate] = []
        for i, c in enumerate(session.candidates):
            if i < len(checks) and checks[i].isChecked():
                selected.append(c)
        return selected

    def _run_with_error_box(self, action: Callable[[], None]):
        try:
            action()
        except UnsupportedFileError as exc:
            QMessageBox.warning(self, "格式不支持", str(exc))
            self.status.setText("处理失败 · 文件格式不支持")
        except KeyPasswordError as exc:
            QMessageBox.warning(self, "Key 错误", str(exc))
            self.status.setText("还原失败 · Key 密码错误或 Key 文件异常")
        except Exception as exc:
            QMessageBox.critical(self, "处理失败", f"发生错误：{exc}")
            self.status.setText("处理失败 · 请查看文件是否被占用或格式是否正确")

    def scan_docx(self):
        def run():
            path = self.docx_drop.file_path
            if not path:
                QMessageBox.warning(self, "提示", "请先选择 DOCX 文件")
                return
            self.status.setText("正在识别 DOCX，请稍候...")
            session = scan_file(path)
            if session.file_type != "docx":
                QMessageBox.warning(self, "提示", "一键脱敏当前只支持 DOCX。PDF 请切换到 PDF 单向脱敏。")
                return
            self.docx_session = session
            self._populate_table(self.docx_table, self._docx_checks, session.candidates)
            self.status.setText(f"识别完成 · 候选 {len(session.candidates)} 项 · 勾选确认后生成")
        self._run_with_error_box(run)

    def scan_pdf(self):
        def run():
            path = self.pdf_drop.file_path
            if not path:
                QMessageBox.warning(self, "提示", "请先选择 PDF 文件")
                return
            self.status.setText("正在识别 PDF，请稍候...")
            session = scan_file(path)
            if session.file_type != "pdf":
                QMessageBox.warning(self, "提示", "PDF 单向脱敏只支持 PDF 文件。")
                return
            self.pdf_session = session
            self._populate_table(self.pdf_table, self._pdf_checks, session.candidates)
            self.status.setText(f"PDF 识别完成 · 候选 {len(session.candidates)} 项 · 勾选确认后生成")
        self._run_with_error_box(run)

    def generate_docx(self):
        def run():
            session = self.docx_session
            if session is None:
                QMessageBox.warning(self, "提示", "请先识别 DOCX 文件")
                return
            selected = self._selected_candidates(session, self._docx_checks)
            if not selected:
                QMessageBox.warning(self, "提示", "请至少勾选一条需要脱敏的内容")
                return
            default_name = str(Path(session.file_path).with_name(Path(session.file_path).stem + "_脱敏.docx"))
            out_path, _ = QFileDialog.getSaveFileName(self, "保存脱敏 DOCX", default_name, "Word 文件 (*.docx)")
            if not out_path:
                return
            key_default = str(Path(out_path).with_suffix(".key"))
            key_path, _ = QFileDialog.getSaveFileName(self, "保存 Key 文件", key_default, "Key 文件 (*.key)")
            if not key_path:
                return
            self.status.setText("正在生成脱敏文件和 Key，请稍候...")
            count, _blob = mask_docx_job(session, selected, out_path, key_path, self.docx_key_input.text())
            self.status.setText(f"生成完成 · 脱敏替换 {count} 处 · Key 已加密保存")
            QMessageBox.information(self, "生成完成", f"脱敏文件：{out_path}\nKey 文件：{key_path}\n替换位置：{count} 处")
        self._run_with_error_box(run)

    def generate_pdf(self):
        def run():
            session = self.pdf_session
            if session is None:
                QMessageBox.warning(self, "提示", "请先识别 PDF 文件")
                return
            selected = self._selected_candidates(session, self._pdf_checks)
            if not selected:
                QMessageBox.warning(self, "提示", "请至少勾选一条需要脱敏的内容")
                return
            default_name = str(Path(session.file_path).with_name(Path(session.file_path).stem + "_脱敏.pdf"))
            out_path, _ = QFileDialog.getSaveFileName(self, "保存脱敏 PDF", default_name, "PDF 文件 (*.pdf)")
            if not out_path:
                return
            self.status.setText("正在生成 PDF 单向脱敏文件，请稍候...")
            count = redact_pdf_job(session, selected, out_path)
            self.status.setText(f"PDF 生成完成 · redaction {count} 处")
            QMessageBox.information(self, "生成完成", f"脱敏 PDF：{out_path}\n处理位置：{count} 处")
        self._run_with_error_box(run)

    def restore_docx(self):
        def run():
            docx_path = self.restore_docx_drop.file_path
            key_path = self.restore_key_drop.file_path
            if not docx_path or not key_path:
                QMessageBox.warning(self, "提示", "请先选择脱敏 DOCX 和 Key 文件")
                return
            default_name = str(Path(docx_path).with_name(Path(docx_path).stem + "_已还原.docx"))
            out_path, _ = QFileDialog.getSaveFileName(self, "保存还原 DOCX", default_name, "Word 文件 (*.docx)")
            if not out_path:
                return
            self.status.setText("正在校验 Key 并还原 DOCX，请稍候...")
            count = restore_docx_job(docx_path, key_path, out_path, self.restore_key_input.text())
            self.status.setText(f"还原完成 · 替换 {count} 处")
            QMessageBox.information(self, "还原完成", f"还原文件：{out_path}\n还原位置：{count} 处")
        self._run_with_error_box(run)

    def add_candidate_to_dict(self, cand: SensitiveCandidate):
        add_dictionary_item(
            term=cand.original,
            sensitive_type=cand.sensitive_type,
            match_mode="精确匹配",
            default_checked=True,
            remark="从识别结果加入",
        )
        QMessageBox.information(self, "已加入字典", f"已加入：{cand.original}")

    def open_dictionary(self):
        DictionaryDialog(self).exec()

    def open_history(self):
        HistoryDialog(self).exec()

    def _apply_style(self):
        self.setStyleSheet(
            """
            QWidget { font-family: 'Microsoft YaHei', 'PingFang SC'; font-size: 14px; color: #172033; }
            #appTitle { font-size: 22px; font-weight: 800; }
            #slogan { color: #64748B; }
            #tipText, .QLabel { color: #52657A; }
            QPushButton { padding: 8px 14px; border: 1px solid #CBD5E1; border-radius: 8px; background: #FFFFFF; }
            QPushButton:hover { background: #F1F5F9; }
            QPushButton:pressed { background: #E2E8F0; }
            QLineEdit, QComboBox { padding: 8px; border: 1px solid #CBD5E1; border-radius: 8px; background: #FFFFFF; }
            QPlainTextEdit { border: 1px solid #CBD5E1; border-radius: 8px; background: #FFFFFF; }
            QTabWidget::pane { border: 1px solid #E2E8F0; border-radius: 10px; background: #FFFFFF; }
            QTabBar::tab { padding: 10px 22px; border: 1px solid #E2E8F0; border-bottom: none; border-top-left-radius: 8px; border-top-right-radius: 8px; background: #F8FAFC; }
            QTabBar::tab:selected { background: #FFFFFF; color: #1D4ED8; font-weight: 700; }
            #dropBox { border: 2px dashed #94A3B8; border-radius: 14px; background: #F8FAFC; min-height: 150px; }
            #dropBox:hover { background: #F1F5F9; border-color: #2563EB; }
            #dropTitle { font-size: 17px; font-weight: 700; color: #1F2937; }
            #dropTip { color: #64748B; }
            #qrCard { border: 1px solid #E2E8F0; border-radius: 12px; background: #FFFFFF; padding: 8px; }
            #qrPlaceholder { border: 1px dashed #CBD5E1; border-radius: 8px; min-height: 96px; color: #94A3B8; }
            #cardTitle { font-weight: 700; color: #1F2937; }
            #statusBar { color: #475569; padding-top: 6px; }
            QTableWidget { border: 1px solid #E2E8F0; border-radius: 8px; gridline-color: #E2E8F0; }
            QHeaderView::section { background: #F8FAFC; border: 0; border-bottom: 1px solid #E2E8F0; padding: 8px; font-weight: 700; }
            """
        )
