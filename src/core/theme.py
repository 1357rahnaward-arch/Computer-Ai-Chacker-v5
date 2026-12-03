"""Dark futuristic theme for PySide6."""
from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory

from .config import CONFIG_NAME, CONFIG_SECTION, SETTINGS_DARK_THEME, SETTINGS_GROUP, resource_path

# Core palette.
BLACK = "#05070d"
DARK_NAVY = "#0a0f1c"
PANEL = "#0e1424"
PANEL_2 = "#121a2d"
BORDER = "#1e2a44"
BLUE = "#2563eb"
NEON_BLUE = "#00e5ff"
CYAN = "#38bdf8"
WHITE = "#f8fafc"
MUTED = "#94a3b8"
GREEN = "#22c55e"
YELLOW = "#facc15"
RED = "#ef4444"


def apply_theme(app: QApplication) -> None:
    settings = QSettings(CONFIG_NAME, CONFIG_SECTION)
    settings.beginGroup(SETTINGS_GROUP)
    _dark = settings.value(SETTINGS_DARK_THEME, True, type=bool)  # app is dark; setting kept
    settings.endGroup()

    style = QStyleFactory.create("Fusion")
    if style is not None:
        app.setStyle(style)

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BLACK))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(WHITE))
    palette.setColor(QPalette.ColorRole.Base, QColor(PANEL))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(PANEL_2))
    palette.setColor(QPalette.ColorRole.Text, QColor(WHITE))
    palette.setColor(QPalette.ColorRole.Button, QColor(PANEL_2))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(WHITE))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(BLUE))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(WHITE))
    palette.setColor(QPalette.ColorRole.Link, QColor(NEON_BLUE))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(MUTED))
    app.setPalette(palette)

    font = QFont()
    font.setFamilies(["Segoe UI", "Segoe UI Variable", "Tahoma", "Arial", "sans-serif"])
    font.setPointSize(10)
    app.setFont(font)

    qss_path = resource_path("assets/app.qss")
    try:
        qss = qss_path.read_text(encoding="utf-8")
    except OSError:
        qss = ""
    app.setStyleSheet(qss)


def apply_language(app: QApplication, language_code: str) -> None:
    rtl = language_code in ("fa", "ar", "ps")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight)
    # If Qt translations exist later, install QTranslator here. UI strings remain English today.
    for widget in app.topLevelWidgets():
        widget.update()
        widget.repaint()
