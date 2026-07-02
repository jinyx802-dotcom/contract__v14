from __future__ import annotations

from app.models import Location, SensitiveCandidate
from .normalizer import normalized_key

TYPE_PRIORITY = {
    "身份证号": 100,
    "统一社会信用代码": 95,
    "纳税人识别号": 94,
    "银行卡号": 90,
    "银行账号": 88,
    "手机号": 85,
    "座机号": 82,
    "邮箱": 80,
    "公司名称": 75,
    "公司简称": 73,
    "开户银行": 70,
    "银行信息": 70,
    "地址": 65,
    "人名": 60,
    "项目名称": 50,
    "客户名称": 48,
    "供应商名称": 48,
    "网址": 40,
    "IP地址": 35,
    "金额": 20,
    "日期": 10,
    "其他": 1,
}
CONF_PRIORITY = {"高": 3, "中": 2, "低": 1}
SOURCE_PRIORITY = {"补充字典": 5, "合同字段": 4, "系统规则": 3, "实体传播": 2, "用户新增": 1}


def _score(c: SensitiveCandidate) -> tuple[int, int, int, int]:
    return (
        TYPE_PRIORITY.get(c.sensitive_type, 0),
        CONF_PRIORITY.get(c.confidence, 0),
        SOURCE_PRIORITY.get(c.source, 0),
        len(normalized_key(c.original)),
    )


def _overlap(a: Location, b: Location) -> bool:
    if a.unit_id != b.unit_id or a.start is None or a.end is None or b.start is None or b.end is None:
        return False
    return max(a.start, b.start) < min(a.end, b.end)


def resolve_position_conflicts(candidates: list[SensitiveCandidate]) -> list[SensitiveCandidate]:
    """同一 unit 的区间冲突合并，保留优先级更高/更长/更可信的候选。"""
    selected: list[SensitiveCandidate] = []
    for cand in sorted(candidates, key=_score, reverse=True):
        loc = cand.locations[0] if cand.locations else None
        if not loc:
            selected.append(cand)
            continue
        conflict = False
        for chosen in selected:
            if not chosen.locations:
                continue
            if _overlap(loc, chosen.locations[0]):
                conflict = True
                break
        if not conflict:
            selected.append(cand)
    return selected


def group_same_entities(candidates: list[SensitiveCandidate]) -> list[SensitiveCandidate]:
    """同一原文多次出现时合并展示，并统一 token。"""
    best: dict[str, SensitiveCandidate] = {}
    for c in candidates:
        key = normalized_key(c.original)
        if not key:
            continue
        existing = best.get(key)
        if existing is None:
            best[key] = c
            continue
        if _score(c) > _score(existing):
            c.locations.extend(existing.locations)
            best[key] = c
        else:
            existing.locations.extend(c.locations)
            if c.checked:
                existing.checked = True

    result = list(best.values())
    result.sort(key=lambda c: (_score(c), c.original), reverse=True)
    for i, c in enumerate(result):
        c.masked = f"***{i}***"
    return result


def merge_candidates(candidates: list[SensitiveCandidate]) -> list[SensitiveCandidate]:
    first = resolve_position_conflicts(candidates)
    return group_same_entities(first)
