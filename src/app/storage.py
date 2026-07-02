from __future__ import annotations

import csv
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS custom_dictionary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    term TEXT NOT NULL,
    sensitive_type TEXT NOT NULL DEFAULT '其他',
    match_mode TEXT NOT NULL DEFAULT '精确匹配',
    default_checked INTEGER NOT NULL DEFAULT 1,
    enabled INTEGER NOT NULL DEFAULT 1,
    remark TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_custom_dictionary_enabled
ON custom_dictionary(enabled, sensitive_type);

CREATE UNIQUE INDEX IF NOT EXISTS idx_custom_dictionary_term_type_mode
ON custom_dictionary(term, sensitive_type, match_mode);

CREATE TABLE IF NOT EXISTS job_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_type TEXT NOT NULL,
    original_filename TEXT,
    file_hash TEXT,
    item_count INTEGER DEFAULT 0,
    status TEXT NOT NULL,
    result_file_path TEXT,
    key_file_path TEXT,
    rule_version TEXT,
    algorithm_version TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def insert_history(
    *,
    operation_type: str,
    original_filename: str | None,
    file_hash: str | None,
    item_count: int,
    status: str,
    result_file_path: str | None,
    key_file_path: str | None,
    rule_version: str,
    algorithm_version: str,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO job_history(
                operation_type, original_filename, file_hash, item_count, status,
                result_file_path, key_file_path, rule_version, algorithm_version, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                operation_type,
                original_filename,
                file_hash,
                item_count,
                status,
                result_file_path,
                key_file_path,
                rule_version,
                algorithm_version,
                now_text(),
            ),
        )
        conn.commit()


def add_dictionary_item(
    *,
    term: str,
    sensitive_type: str = "其他",
    match_mode: str = "精确匹配",
    default_checked: bool = True,
    enabled: bool = True,
    remark: str = "",
) -> None:
    term = term.strip()
    if not term:
        return
    now = now_text()
    with connect() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO custom_dictionary(
                term, sensitive_type, match_mode, default_checked, enabled, remark, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (term, sensitive_type, match_mode, int(default_checked), int(enabled), remark, now, now),
        )
        conn.commit()


def list_dictionary(limit: int = 1000) -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM custom_dictionary ORDER BY enabled DESC, id DESC LIMIT ?", (limit,)
        ).fetchall()


def delete_dictionary_items(ids: Iterable[int]) -> None:
    ids = list(ids)
    if not ids:
        return
    placeholders = ",".join("?" for _ in ids)
    with connect() as conn:
        conn.execute(f"DELETE FROM custom_dictionary WHERE id IN ({placeholders})", ids)
        conn.commit()


def toggle_dictionary_items(ids: Iterable[int]) -> None:
    ids = list(ids)
    if not ids:
        return
    placeholders = ",".join("?" for _ in ids)
    now = now_text()
    with connect() as conn:
        conn.execute(
            f"UPDATE custom_dictionary SET enabled = CASE enabled WHEN 1 THEN 0 ELSE 1 END, updated_at=? WHERE id IN ({placeholders})",
            [now, *ids],
        )
        conn.commit()


def export_dictionary_csv(path: str | Path) -> None:
    rows = list_dictionary(100000)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["敏感词", "类型", "匹配方式", "默认勾选", "启用", "备注", "创建时间", "更新时间"])
        for r in rows:
            writer.writerow([
                r["term"],
                r["sensitive_type"],
                r["match_mode"],
                "是" if r["default_checked"] else "否",
                "是" if r["enabled"] else "否",
                r["remark"] or "",
                r["created_at"],
                r["updated_at"],
            ])


def clear_history() -> None:
    with connect() as conn:
        conn.execute("DELETE FROM job_history")
        conn.commit()


def export_history_csv(path: str | Path) -> None:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM job_history ORDER BY id DESC").fetchall()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["操作时间", "操作类型", "原文件名", "文件hash", "处理数量", "状态", "结果文件路径", "Key文件路径", "规则版本", "算法版本"])
        for r in rows:
            writer.writerow([
                r["created_at"],
                r["operation_type"],
                r["original_filename"] or "",
                r["file_hash"] or "",
                r["item_count"],
                r["status"],
                r["result_file_path"] or "",
                r["key_file_path"] or "",
                r["rule_version"] or "",
                r["algorithm_version"] or "",
            ])
