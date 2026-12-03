"""Formatting helpers. Unknown values become 'Unavailable'; nothing is faked."""
from __future__ import annotations

UNAVAILABLE = "Unavailable"


def format_bytes(value: int | float | None, fraction_digits: int = 1) -> str:
    if value is None:
        return UNAVAILABLE
    try:
        num = float(value)
    except (TypeError, ValueError):
        return UNAVAILABLE
    if num < 0 or num != num or num == float("inf"):
        return UNAVAILABLE
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    idx = 0
    while num >= 1024 and idx < len(units) - 1:
        num /= 1024
        idx += 1
    if idx == 0:
        return f"{int(num)} {units[idx]}"
    return f"{num:.{fraction_digits}f} {units[idx]}"


def format_gb(value_bytes: int | float | None, fraction_digits: int = 1) -> str:
    if value_bytes is None:
        return UNAVAILABLE
    try:
        gb = float(value_bytes) / (1024 ** 3)
    except (TypeError, ValueError):
        return UNAVAILABLE
    return f"{gb:.{fraction_digits}f} GB"


def format_percent(value: float | int | None, fraction_digits: int = 0) -> str:
    if value is None:
        return UNAVAILABLE
    try:
        num = float(value)
    except (TypeError, ValueError):
        return UNAVAILABLE
    if num != num or num == float("inf"):
        return UNAVAILABLE
    return f"{num:.{fraction_digits}f}%"


def format_mhz(value: float | int | None, fraction_digits: int = 0) -> str:
    if value is None:
        return UNAVAILABLE
    try:
        num = float(value)
    except (TypeError, ValueError):
        return UNAVAILABLE
    return f"{num:.{fraction_digits}f} MHz"


def format_float(value: float | int | None, fraction_digits: int = 1, suffix: str = "") -> str:
    if value is None:
        return UNAVAILABLE
    try:
        num = float(value)
    except (TypeError, ValueError):
        return UNAVAILABLE
    return f"{num:.{fraction_digits}f}{suffix}"


def or_unavailable(value: object | None) -> str:
    if value is None:
        return UNAVAILABLE
    text = str(value).strip()
    return text if text else UNAVAILABLE
