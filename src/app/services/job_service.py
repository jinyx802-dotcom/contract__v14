from __future__ import annotations

from pathlib import Path
from typing import Iterable

from app.config import ALGORITHM_VERSION, RULE_VERSION
from app.engine.docx_processor import mask_docx, restore_docx
from app.engine.key_crypto import decrypt_key_payload, encrypt_key_payload
from app.engine.pdf_processor import redact_pdf
from app.models import ScanSession, SensitiveCandidate
from app.storage import insert_history, now_text


def build_key_payload(session: ScanSession, selected: list[SensitiveCandidate]) -> dict:
    return {
        "version": "14.0",
        "algorithm_version": ALGORITHM_VERSION,
        "rule_version": RULE_VERSION,
        "file_hash": session.file_hash,
        "created_at": now_text(),
        "items": [c.to_key_item() for c in selected],
    }


def selected_to_key_items(selected: list[SensitiveCandidate]) -> list[dict]:
    return [c.to_key_item() for c in selected]


def mask_docx_job(session: ScanSession, selected: list[SensitiveCandidate], output_path: str, key_path: str, password: str) -> tuple[int, bytes]:
    payload = build_key_payload(session, selected)
    key_blob = encrypt_key_payload(payload, password)
    count = mask_docx(session.file_path, output_path, payload["items"])
    Path(key_path).write_bytes(key_blob)
    insert_history(
        operation_type="DOCX 可还原脱敏",
        original_filename=Path(session.file_path).name,
        file_hash=session.file_hash,
        item_count=len(selected),
        status="成功",
        result_file_path=output_path,
        key_file_path=key_path,
        rule_version=RULE_VERSION,
        algorithm_version=ALGORITHM_VERSION,
    )
    return count, key_blob


def redact_pdf_job(session: ScanSession, selected: list[SensitiveCandidate], output_path: str) -> int:
    items = selected_to_key_items(selected)
    count = redact_pdf(session.file_path, output_path, items)
    insert_history(
        operation_type="PDF 单向脱敏",
        original_filename=Path(session.file_path).name,
        file_hash=session.file_hash,
        item_count=len(selected),
        status="成功",
        result_file_path=output_path,
        key_file_path=None,
        rule_version=RULE_VERSION,
        algorithm_version=ALGORITHM_VERSION,
    )
    return count


def restore_docx_job(input_docx: str, key_file: str, output_path: str, password: str) -> int:
    payload = decrypt_key_payload(Path(key_file).read_bytes(), password)
    count = restore_docx(input_docx, output_path, payload)
    insert_history(
        operation_type="DOCX Key 还原",
        original_filename=Path(input_docx).name,
        file_hash=payload.get("file_hash"),
        item_count=len(payload.get("items", [])),
        status="成功",
        result_file_path=output_path,
        key_file_path=key_file,
        rule_version=payload.get("rule_version") or RULE_VERSION,
        algorithm_version=payload.get("algorithm_version") or ALGORITHM_VERSION,
    )
    return count
