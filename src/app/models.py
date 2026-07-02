from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Literal, Any

Confidence = Literal["高", "中", "低"]
Source = Literal["系统规则", "合同字段", "补充字典", "实体传播", "用户新增"]


@dataclass
class Location:
    unit_id: str
    part: str
    start: int | None = None
    end: int | None = None
    page: int | None = None
    paragraph_index: int | None = None
    table_index: int | None = None
    row_index: int | None = None
    col_index: int | None = None

    def display(self) -> str:
        if self.page is not None:
            return f"第 {self.page + 1} 页"
        pieces = [self.part]
        if self.paragraph_index is not None:
            pieces.append(f"段落 {self.paragraph_index + 1}")
        if self.table_index is not None:
            pieces.append(f"表格 {self.table_index + 1}")
        if self.row_index is not None and self.col_index is not None:
            pieces.append(f"{self.row_index + 1}行{self.col_index + 1}列")
        return " / ".join(pieces)


@dataclass
class SensitiveCandidate:
    checked: bool
    sensitive_type: str
    original: str
    masked: str
    context: str
    source: Source
    confidence: Confidence
    locations: list[Location] = field(default_factory=list)

    def location_text(self) -> str:
        if not self.locations:
            return "-"
        shown = [loc.display() for loc in self.locations[:3]]
        if len(self.locations) > 3:
            shown.append(f"等 {len(self.locations)} 处")
        return "；".join(shown)

    def to_key_item(self) -> dict[str, Any]:
        return {
            "token": self.masked,
            "type": self.sensitive_type,
            "original": self.original,
            "masked": self.masked,
            "source": self.source,
            "confidence": self.confidence,
            "locations": [asdict(loc) for loc in self.locations],
        }


@dataclass
class DocumentTextUnit:
    unit_id: str
    part: str
    text: str
    page: int | None = None
    paragraph_index: int | None = None
    table_index: int | None = None
    row_index: int | None = None
    col_index: int | None = None


@dataclass
class ScanSession:
    file_path: str
    file_type: str
    file_hash: str
    units: list[DocumentTextUnit]
    candidates: list[SensitiveCandidate]

    def full_text(self) -> str:
        return "\n".join(u.text for u in self.units if u.text)
