from __future__ import annotations

import re

from app.models import DocumentTextUnit, SensitiveCandidate
from app.storage import connect
from .rules import make_candidate


def load_enabled_terms() -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM custom_dictionary WHERE enabled=1 ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def detect_by_dictionary(units: list[DocumentTextUnit], start_index: int = 0) -> list[SensitiveCandidate]:
    items: list[SensitiveCandidate] = []
    terms = load_enabled_terms()
    if not terms:
        return items

    for unit in units:
        text = unit.text or ""
        if not text:
            continue
        for row in terms:
            term = (row.get("term") or "").strip()
            if not term:
                continue
            mode = row.get("match_mode") or "精确匹配"
            if mode == "正则匹配":
                try:
                    matches = list(re.finditer(term, text))
                except re.error:
                    continue
            else:
                # 精确匹配/包含匹配在文本层都表现为字面量命中，区别主要是管理语义。
                matches = list(re.finditer(re.escape(term), text))

            for m in matches:
                items.append(
                    make_candidate(
                        unit=unit,
                        sensitive_type=row.get("sensitive_type") or "其他",
                        original=m.group(0),
                        start=m.start(),
                        end=m.end(),
                        source="补充字典",
                        confidence="高",
                        checked=bool(row.get("default_checked", 1)),
                        token_index=start_index + len(items),
                    )
                )
    return items
