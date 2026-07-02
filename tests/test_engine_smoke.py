from pathlib import Path
import tempfile

from docx import Document

from app.engine.scanner import scan_file
from app.storage import init_db
from app.services.job_service import mask_docx_job, restore_docx_job


def test_docx_mask_restore_smoke():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        src = base / "合同.docx"
        masked = base / "合同_脱敏.docx"
        key = base / "合同_脱敏.key"
        restored = base / "合同_还原.docx"
        doc = Document()
        doc.add_paragraph("甲方：成都星河科技有限公司")
        doc.add_paragraph("联系人：张三，电话：13812345678")
        doc.add_paragraph("注册地址：四川省成都市高新区天府大道1号")
        doc.save(src)

        init_db()
        session = scan_file(src)
        assert session.candidates
        selected = session.candidates
        mask_docx_job(session, selected, str(masked), str(key), "123456")
        assert masked.exists()
        assert key.exists()

        restore_docx_job(str(masked), str(key), str(restored), "123456")
        assert restored.exists()
        text = "\n".join(p.text for p in Document(str(restored)).paragraphs)
        assert "成都星河科技有限公司" in text
        assert "13812345678" in text
