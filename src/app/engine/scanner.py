from __future__ import annotations

from pathlib import Path

from app.models import DocumentTextUnit, ScanSession, SensitiveCandidate
from .dictionary import detect_by_dictionary
from .docx_processor import extract_docx_units
from .file_hash import sha256_file
from .merge import merge_candidates
from .pdf_processor import extract_pdf_units
from .rules import detect_company_and_address, detect_context_fields, detect_strong_rules, propagate_entities

SUPPORTED_SCAN_EXTS = {".docx", ".pdf"}


class UnsupportedFileError(ValueError):
    pass


def extract_units(path: str | Path) -> tuple[str, list[DocumentTextUnit]]:
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".docx":
        return "docx", extract_docx_units(p)
    if ext == ".pdf":
        return "pdf", extract_pdf_units(p)
    if ext == ".doc":
        raise UnsupportedFileError("暂不直接解析 .doc，请先用 Word/WPS 另存为 .docx 后再处理。")
    raise UnsupportedFileError(f"暂不支持该文件格式：{ext or '未知'}")


def scan_units(units: list[DocumentTextUnit]) -> list[SensitiveCandidate]:
    candidates: list[SensitiveCandidate] = []
    candidates += detect_strong_rules(units, len(candidates))
    candidates += detect_context_fields(units, len(candidates))
    candidates += detect_company_and_address(units, len(candidates))
    candidates += detect_by_dictionary(units, len(candidates))
    # 先做一次合并，再实体传播，减少无效传播。
    merged_seed = merge_candidates(candidates)
    candidates += propagate_entities(units, merged_seed, len(candidates))
    return merge_candidates(candidates)


def scan_file(path: str | Path) -> ScanSession:
    p = Path(path)
    file_type, units = extract_units(p)
    candidates = scan_units(units)
    return ScanSession(
        file_path=str(p),
        file_type=file_type,
        file_hash=sha256_file(p),
        units=units,
        candidates=candidates,
    )
