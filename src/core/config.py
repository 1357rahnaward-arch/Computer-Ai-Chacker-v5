"""Central configuration. No hardware claims are made here."""
from __future__ import annotations

import sys
from pathlib import Path

APP_NAME = "Computer AI Checker"
APP_TITLE = "Computer AI Checker v1.0"
APP_VERSION = "1.0"
APP_DISPLAY_VERSION = "v1.0"
APP_ID = "ComputerAIChecker"
ORGANIZATION = "ComputerAIChecker"
CONFIG_NAME = "ComputerAIChecker"
CONFIG_SECTION = "v1.0"

UNAVAILABLE = "Unavailable"
NOT_DETECTED = "Not detected"

REFRESH_DEFAULT_MS = 2000
REFRESH_MIN_MS = 500
REFRESH_MAX_MS = 10000

# Windows 10/11 64-bit target. No data is faked.
SUPPORTED_OS = ("Windows 10 64-bit", "Windows 11 64-bit")

# Language settings if practical. UI text remains English unless translations exist.
SUPPORTED_LANGUAGES = [
    ("en", "English", "English", "🇬🇧", False),
    ("fa", "فارسی", "Persian", "🇮🇷", True),
    ("ps", "پښتو", "Pashto", "🇦🇫", True),
    ("ar", "العربية", "Arabic", "🇸🇦", True),
    ("fr", "Français", "French", "🇫🇷", False),
    ("de", "Deutsch", "German", "🇩🇪", False),
    ("ru", "Русский", "Russian", "🇷🇺", False),
    ("zh", "中文", "Chinese", "🇨🇳", False),
    ("es", "Español", "Spanish", "🇪🇸", False),
]
DEFAULT_LANGUAGE = "en"

SETTINGS_DARK_THEME = "dark_theme"
SETTINGS_REFRESH_MS = "refresh_ms"
SETTINGS_LANGUAGE = "language"
SETTINGS_SHOW_UNKNOWN = "show_unknown"
SETTINGS_GROUP = CONFIG_SECTION


def resource_path(relative: str | Path) -> Path:
    """Return path to bundled asset in dev and PyInstaller onefile."""
    rel = Path(relative)
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass) / rel
    return project_root() / rel


def project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]


def assets_dir() -> Path:
    return resource_path("assets")
