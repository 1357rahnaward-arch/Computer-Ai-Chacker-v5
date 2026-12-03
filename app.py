"""Computer AI Checker v1.0 — Windows 10/11 64-bit.

PySide6 + psutil + WMI/CIM + optional NVIDIA NVML. Real read-only scanning.
Unknown -> Unavailable. No faked hardware. No sensor crash. PyInstaller-ready.
"""
from __future__ import annotations

import sys

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from src.core.config import (
    APP_DISPLAY_VERSION,
    APP_ID,
    APP_NAME,
    APP_VERSION,
    CONFIG_NAME,
    CONFIG_SECTION,
    ORGANIZATION,
    SETTINGS_GROUP,
    SETTINGS_LANGUAGE,
    assets_dir,
)
from src.core.theme import apply_language, apply_theme
from src.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORGANIZATION)
    app.setApplicationVersion(APP_VERSION)
    app.setApplicationDisplayName(APP_NAME + " " + APP_DISPLAY_VERSION)
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(QIcon(str(assets_dir() / "app_icon.ico")))

    apply_theme(app)

    settings = QSettings(CONFIG_NAME, CONFIG_SECTION)
    settings.beginGroup(SETTINGS_GROUP)
    language = str(settings.value(SETTINGS_LANGUAGE, "en", type=str) or "en")
    settings.endGroup()
    apply_language(app, language)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
