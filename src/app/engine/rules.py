from __future__ import annotations

import re
from dataclasses import replace

from app.models import DocumentTextUnit, Location, SensitiveCandidate
from .normalizer import normalize_text, compact_digits, normalized_key

MASK_TEMPLATE = "***{index}***"

# 强格式规则：尽量允许合同中常见空格/短横线拆分。
STRONG_RULES: list[tuple[str, re.Pattern[str], str, bool]] = [
    ("手机号", re.compile(r"(?<!\d)(?:1[3-9]\d[\s-]?\d{4}[\s-]?\d{4})(?!\d)"), "高", True),
    ("身份证号", re.compile(r"(?<!\d)(?:\d{6}[\s-]?\d{4}[\s-]?\d{2}[\s-]?\d{2}[\s-]?\d{3}[\dXx])(?!\d)"), "高", True),
    ("邮箱", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), "高", True),
    ("统一社会信用代码", re.compile(r"(?<![0-9A-Z])[0-9A-Z]{18}(?![0-9A-Z])"), "高", True),
    ("座机号", re.compile(r"(?<!\d)(?:0\d{2,3}[\s-]?\d{7,8})(?!\d)"), "中", True),
    # 银行卡号和账号容易与统一社会信用代码/身份证冲突，后续由冲突合并处理。
    ("银行卡号", re.compile(r"(?<!\d)(?:\d[\s-]?){16,24}(?!\d)"), "中", True),
    ("网址", re.compile(r"(?:https?://|www\.)[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%\-]+"), "中", True),
    ("IP地址", re.compile(r"(?<!\d)(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?!\d)"), "中", True),
]

FIELD_PATTERNS: list[tuple[str, re.Pattern[str], str, bool]] = [
    (
        "公司名称",
        re.compile(r"(?:甲方|乙方|丙方|委托方|受托方|采购方|供应商|服务方|客户方|开户名称)\s*[:：]\s*([^\n\r，,；;]{2,80})"),
        "中",
        True,
    ),
    (
        "人名",
        re.compile(r"(?:联系人|经办人|授权代表|法定代表人|法人代表|负责人|收件人|签字人)\s*[:：]\s*([\u4e00-\u9fa5·]{2,8})"),
        "中",
        True,
    ),
    (
        "地址",
        re.compile(r"(?:联系地址|注册地址|住所地|住所|通讯地址|收货地址|办公地址|地址)\s*[:：]\s*([^\n\r；;]{5,120})"),
        "中",
        True,
    ),
    (
        "开户银行",
        re.compile(r"(?:开户银行|开户行)\s*[:：]\s*([^\n\r；;]{4,100})"),
        "中",
        True,
    ),
    (
        "银行账号",
        re.compile(r"(?:银行账号|银行账户|账号|账户)\s*[:：]\s*([0-9\s-]{12,30})"),
        "高",
        True,
    ),
    (
        "纳税人识别号",
        re.compile(r"(?:纳税人识别号|税号)\s*[:：]\s*([0-9A-Z]{12,25})"),
        "高",
        True,
    ),
]

COMPANY_SUFFIX_RE = re.compile(
    r"[\u4e00-\u9fa5A-Za-z0-9（）()·]{2,50}(?:有限责任公司|股份有限公司|集团有限公司|有限公司|分公司|支行|银行|学校|医院|事务所|研究院|合作社|委员会|管理局|服务中心|个体工商户)"
)

ADDRESS_HINT_RE = re.compile(
    r"[\u4e00-\u9fa5]{2,}(?:省|市|自治区|区|县|镇|乡|街道|路|大道|号|栋|幢|单元|楼|室|园区|大厦|广场|中心)[\u4e00-\u9fa50-9A-Za-z（）()\-号栋幢单元楼室]{2,80}"
)

NOISE_VALUE_PREFIX_RE = re.compile(r"^(?:以下简称|以下称|简称|为|是|：|:)\s*")


def context_of(text: str, start: int, end: int, width: int = 22) -> str:
    return text[max(0, start - width): min(len(text), end + width)].replace("\n", " ")


def clean_field_value(value: str) -> str:
    value = normalize_text(value).strip(" ：:，,；;。.")
    value = NOISE_VALUE_PREFIX_RE.sub("", value).strip()
    # 同一段中常有 “甲方：A 联系人：B”，遇到下一字段就截断。
    value = re.split(r"\s+(?:联系人|联系电话|电话|地址|法定代表人|开户银行|银行账号|乙方|甲方|丙方)\s*[:：]", value)[0].strip()
    return value.strip(" ：:，,；;。.")


def make_location(unit: DocumentTextUnit, start: int, end: int) -> Location:
    return Location(
        unit_id=unit.unit_id,
        part=unit.part,
        start=start,
        end=end,
        page=unit.page,
        paragraph_index=unit.paragraph_index,
        table_index=unit.table_index,
        row_index=unit.row_index,
        col_index=unit.col_index,
    )


def make_candidate(
    *,
    unit: DocumentTextUnit,
    sensitive_type: str,
    original: str,
    start: int,
    end: int,
    source: str,
    confidence: str,
    checked: bool,
    token_index: int,
) -> SensitiveCandidate:
    # original 必须尽量保持文档里的展示形态，方便原位替换与 Key 精确还原。
    # 去重/冲突时再使用 normalized_key 做数字压缩。
    display_original = normalize_text(original)
    return SensitiveCandidate(
        checked=checked,
        sensitive_type=sensitive_type,
        original=display_original,
        masked=MASK_TEMPLATE.format(index=token_index),
        context=context_of(unit.text, start, end),
        source=source,  # type: ignore[arg-type]
        confidence=confidence,  # type: ignore[arg-type]
        locations=[make_location(unit, start, end)],
    )


def detect_strong_rules(units: list[DocumentTextUnit], start_index: int = 0) -> list[SensitiveCandidate]:
    candidates: list[SensitiveCandidate] = []
    for unit in units:
        text = normalize_text(unit.text)
        if not text:
            continue
        for sensitive_type, pattern, confidence, checked in STRONG_RULES:
            for m in pattern.finditer(text):
                raw = m.group(0)
                if sensitive_type == "银行卡号":
                    digits = compact_digits(raw)
                    if len(digits) < 16 or len(digits) > 24:
                        continue
                    # 过滤身份证这类 18 位带日期的情况，冲突合并前先降低误伤。
                    if re.fullmatch(r"\d{17}[\dXx]", digits):
                        continue
                candidates.append(
                    make_candidate(
                        unit=unit,
                        sensitive_type=sensitive_type,
                        original=raw,
                        start=m.start(),
                        end=m.end(),
                        source="系统规则",
                        confidence=confidence,
                        checked=checked,
                        token_index=start_index + len(candidates),
                    )
                )
    return candidates


def detect_context_fields(units: list[DocumentTextUnit], start_index: int = 0) -> list[SensitiveCandidate]:
    candidates: list[SensitiveCandidate] = []
    for unit in units:
        text = normalize_text(unit.text)
        if not text:
            continue
        for sensitive_type, pattern, confidence, checked in FIELD_PATTERNS:
            for m in pattern.finditer(text):
                raw = m.group(1)
                value = clean_field_value(raw)
                if not value or len(value) < 2:
                    continue
                start = m.start(1) + raw.find(value) if value in raw else m.start(1)
                end = start + len(value)
                candidates.append(
                    make_candidate(
                        unit=unit,
                        sensitive_type=sensitive_type,
                        original=value,
                        start=start,
                        end=end,
                        source="合同字段",
                        confidence=confidence,
                        checked=checked,
                        token_index=start_index + len(candidates),
                    )
                )
    return candidates


def detect_company_and_address(units: list[DocumentTextUnit], start_index: int = 0) -> list[SensitiveCandidate]:
    candidates: list[SensitiveCandidate] = []
    for unit in units:
        text = normalize_text(unit.text)
        if not text:
            continue
        for m in COMPANY_SUFFIX_RE.finditer(text):
            value = clean_field_value(m.group(0))
            if len(value) < 4:
                continue
            candidates.append(
                make_candidate(
                    unit=unit,
                    sensitive_type="公司名称",
                    original=value,
                    start=m.start(),
                    end=m.end(),
                    source="系统规则",
                    confidence="中",
                    checked=True,
                    token_index=start_index + len(candidates),
                )
            )
        for m in ADDRESS_HINT_RE.finditer(text):
            value = clean_field_value(m.group(0))
            if len(value) < 8:
                continue
            candidates.append(
                make_candidate(
                    unit=unit,
                    sensitive_type="地址",
                    original=value,
                    start=m.start(),
                    end=m.end(),
                    source="系统规则",
                    confidence="低",
                    checked=True,
                    token_index=start_index + len(candidates),
                )
            )
    return candidates


def propagate_entities(units: list[DocumentTextUnit], seeds: list[SensitiveCandidate], start_index: int = 0) -> list[SensitiveCandidate]:
    propagated: list[SensitiveCandidate] = []
    seed_terms: dict[str, SensitiveCandidate] = {}
    for c in seeds:
        key = normalized_key(c.original)
        if c.checked and len(key) >= 2 and c.sensitive_type in {"公司名称", "公司简称", "人名", "地址", "项目名称", "客户名称", "供应商名称", "银行信息", "开户银行"}:
            seed_terms[key] = c

    for unit in units:
        text = normalize_text(unit.text)
        for key, seed in seed_terms.items():
            if not key:
                continue
            for m in re.finditer(re.escape(key), text):
                propagated.append(
                    make_candidate(
                        unit=unit,
                        sensitive_type=seed.sensitive_type,
                        original=m.group(0),
                        start=m.start(),
                        end=m.end(),
                        source="实体传播",
                        confidence="中" if seed.confidence != "高" else "高",
                        checked=seed.checked,
                        token_index=start_index + len(propagated),
                    )
                )
    return propagated
