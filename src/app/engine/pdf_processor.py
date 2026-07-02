from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF

from app.models import DocumentTextUnit


def extract_pdf_units(path: str | Path) -> list[DocumentTextUnit]:
    doc = fitz.open(str(path))
    units: list[DocumentTextUnit] = []
    try:
        for page_index in range(doc.page_count):
            page = doc.load_page(page_index)
            text = page.get_text("text") or ""
            if text.strip():
                units.append(
                    DocumentTextUnit(
                        unit_id=f"pdf:page{page_index}",
                        part="PDF 页面",
                        text=text,
                        page=page_index,
                    )
                )
    finally:
        doc.close()
    return units


def redact_pdf(input_path: str | Path, output_path: str | Path, selected_items: list[dict]) -> int:
    """文字型 PDF 真 redaction。扫描件需要 OCR 坐标，后续扩展。"""
    terms = []
    for item in selected_items:
        original = item.get("original")
        if original and original not in terms:
            terms.append(original)
    terms.sort(key=len, reverse=True)

    doc = fitz.open(str(input_path))
    total = 0
    try:
        for page in doc:
            page_hit = 0
            for term in terms:
                rects = page.search_for(term, quads=False)
                for rect in rects:
                    page.add_redact_annot(rect, text="***", fill=(0, 0, 0), text_color=(1, 1, 1))
                    page_hit += 1
            if page_hit:
                page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)
                total += page_hit
        doc.save(str(output_path), garbage=4, deflate=True, clean=True)
    finally:
        doc.close()
    return total
