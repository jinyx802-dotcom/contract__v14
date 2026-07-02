from __future__ import annotations

import re
import unicodedata


def normalize_text(text: str) -> str:
    """识别前归一化：全角转半角、空格清理、冒号统一。"""
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("：", ":")
    text = re.sub(r"[\u00a0\u2002-\u200b\ufeff]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def compact_digits(text: str) -> str:
    return re.sub(r"(?<=\d)[\s-]+(?=\d)", "", text or "")


def normalized_key(text: str) -> str:
    return compact_digits(normalize_text(text)).strip()
