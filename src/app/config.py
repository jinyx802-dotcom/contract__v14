from __future__ import annotations

import os
import shutil
from pathlib import Path

APP_NAME = "合同脱敏工具"
APP_DISPLAY_NAME = "合同脱敏工具 V14 · 离线安全版"
APP_DIR_NAME = "ContractDesensitizerV14"
RULE_VERSION = "2026.07"
ALGORITHM_VERSION = "engine-2.0"
KEY_FORMAT = "contract-mask-key-v1"


def user_data_dir() -> Path:
    home = Path.home()
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    elif sys_platform_is_macos():
        root = home / "Library" / "Application Support"
    else:
        root = home / ".local" / "share"
    path = root / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def sys_platform_is_macos() -> bool:
    import sys

    return sys.platform == "darwin"


DATA_DIR = user_data_dir()
DB_PATH = DATA_DIR / "app.db"
RESULT_DIR = DATA_DIR / "results"
TEMP_DIR = DATA_DIR / "temp"
LOG_DIR = DATA_DIR / "logs"
EXPORT_DIR = DATA_DIR / "exports"

for _p in (RESULT_DIR, TEMP_DIR, LOG_DIR, EXPORT_DIR):
    _p.mkdir(parents=True, exist_ok=True)


def cleanup_temp_dir() -> None:
    if TEMP_DIR.exists():
        for child in TEMP_DIR.iterdir():
            try:
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
            except Exception:
                pass
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
