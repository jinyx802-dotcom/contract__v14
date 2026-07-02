from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from app.config import APP_DISPLAY_NAME, LOG_DIR, cleanup_temp_dir
from app.storage import init_db
from app.ui.main_window import MainWindow
from app.ui.splash import SplashScreen


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(LOG_DIR / "app.log"),
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        encoding="utf-8",
    )


def main() -> int:
    setup_logging()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_DISPLAY_NAME)
    try:
        cleanup_temp_dir()
        init_db()
    except Exception as exc:
        QMessageBox.critical(None, "启动失败", f"本地数据库初始化失败：{exc}")
        return 1

    splash = SplashScreen(APP_DISPLAY_NAME)
    window = MainWindow(APP_DISPLAY_NAME)
    splash.finished.connect(window.show)
    splash.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
