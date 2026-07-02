from __future__ import annotations

from pathlib import Path
from typing import Iterable

from docx import Document
from docx.document import Document as DocumentObject
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph

from app.models import DocumentTextUnit


def _iter_table_paragraphs(table: Table, table_index: int, prefix: str) -> Iterable[tuple[Paragraph, dict]]:
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            for p_idx, paragraph in enumerate(cell.paragraphs):
                yield paragraph, {
                    "unit_id": f"{prefix}:t{table_index}:r{r_idx}:c{c_idx}:p{p_idx}",
                    "part": "表格",
                    "table_index": table_index,
                    "row_index": r_idx,
                    "col_index": c_idx,
                    "paragraph_index": p_idx,
                }
            for nested_idx, nested in enumerate(cell.tables):
                yield from _iter_table_paragraphs(nested, nested_idx, f"{prefix}:t{table_index}:r{r_idx}:c{c_idx}")


def iter_docx_paragraphs(document: DocumentObject) -> Iterable[tuple[Paragraph, dict]]:
    for idx, paragraph in enumerate(document.paragraphs):
        yield paragraph, {
            "unit_id": f"body:p{idx}",
            "part": "正文",
            "paragraph_index": idx,
        }
    for t_idx, table in enumerate(document.tables):
        yield from _iter_table_paragraphs(table, t_idx, "body")
    for s_idx, section in enumerate(document.sections):
        for h_idx, paragraph in enumerate(section.header.paragraphs):
            yield paragraph, {
                "unit_id": f"section{s_idx}:header:p{h_idx}",
                "part": "页眉",
                "paragraph_index": h_idx,
            }
        for f_idx, paragraph in enumerate(section.footer.paragraphs):
            yield paragraph, {
                "unit_id": f"section{s_idx}:footer:p{f_idx}",
                "part": "页脚",
                "paragraph_index": f_idx,
            }


def extract_docx_units(path: str | Path) -> list[DocumentTextUnit]:
    document = Document(str(path))
    units: list[DocumentTextUnit] = []
    for paragraph, meta in iter_docx_paragraphs(document):
        text = paragraph.text or ""
        if text.strip():
            units.append(DocumentTextUnit(text=text, **meta))
    return units


def _find_non_overlapping_matches(text: str, replacements: list[tuple[str, str]]) -> list[tuple[int, int, str]]:
    matches: list[tuple[int, int, str]] = []
    occupied: list[tuple[int, int]] = []
    for original, masked in sorted(replacements, key=lambda x: len(x[0]), reverse=True):
        if not original:
            continue
        start = 0
        while True:
            idx = text.find(original, start)
            if idx < 0:
                break
            end = idx + len(original)
            if not any(max(idx, a) < min(end, b) for a, b in occupied):
                matches.append((idx, end, masked))
                occupied.append((idx, end))
            start = end
    matches.sort(key=lambda x: x[0], reverse=True)
    return matches


def replace_text_in_paragraph(paragraph: Paragraph, replacements: list[tuple[str, str]]) -> int:
    """跨 run 替换，尽量保留未命中 run 的原样式。命中内容使用起始 run 样式。"""
    runs = paragraph.runs
    if not runs:
        return 0
    full_text = "".join(run.text for run in runs)
    if not full_text:
        return 0

    matches = _find_non_overlapping_matches(full_text, replacements)
    if not matches:
        return 0

    def locate(pos: int) -> tuple[int, int]:
        cursor = 0
        for i, run in enumerate(runs):
            next_cursor = cursor + len(run.text)
            if pos <= next_cursor:
                return i, max(0, pos - cursor)
            cursor = next_cursor
        return len(runs) - 1, len(runs[-1].text)

    replaced_count = 0
    for start, end, new_text in matches:
        if start >= end:
            continue
        s_run_idx, s_off = locate(start)
        e_run_idx, e_off = locate(end)
        if s_run_idx == e_run_idx:
            run = runs[s_run_idx]
            run.text = run.text[:s_off] + new_text + run.text[e_off:]
        else:
            start_run = runs[s_run_idx]
            end_run = runs[e_run_idx]
            start_run.text = start_run.text[:s_off] + new_text + end_run.text[e_off:]
            for i in range(s_run_idx + 1, e_run_idx + 1):
                runs[i].text = ""
        replaced_count += 1
    return replaced_count


def apply_replacements_docx(input_path: str | Path, output_path: str | Path, replacements: list[tuple[str, str]]) -> int:
    document = Document(str(input_path))
    total = 0
    for paragraph, _meta in iter_docx_paragraphs(document):
        total += replace_text_in_paragraph(paragraph, replacements)
    document.save(str(output_path))
    return total


def mask_docx(input_path: str | Path, output_path: str | Path, selected_items: list[dict]) -> int:
    replacements = [(item["original"], item["masked"]) for item in selected_items if item.get("original") and item.get("masked")]
    return apply_replacements_docx(input_path, output_path, replacements)


def restore_docx(input_path: str | Path, output_path: str | Path, key_payload: dict) -> int:
    items = key_payload.get("items", [])
    replacements = [(item["token"], item["original"]) for item in items if item.get("token") and item.get("original")]
    return apply_replacements_docx(input_path, output_path, replacements)
