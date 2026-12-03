"""Reusable PySide6 UI components."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

STATUS_COLORS = {
    "green": "#22c55e",
    "yellow": "#facc15",
    "red": "#ef4444",
    "gray": "#94a3b8",
    "Green": "#22c55e",
    "Yellow": "#facc15",
    "Red": "#ef4444",
    "Gray": "#94a3b8",
    "Compatible": "#22c55e",
    "May run slowly": "#facc15",
    "Not recommended": "#ef4444",
    "Unknown": "#94a3b8",
    "COMPATIBLE": "#22c55e",
    "MAY_RUN_SLOWLY": "#facc15",
    "NOT_RECOMMENDED": "#ef4444",
    "UNKNOWN": "#94a3b8",
}


def clear_layout(layout: QLayout | None) -> None:
    if layout is None:
        return
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget() if item is not None else None
        child = item.layout() if item is not None else None
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        if child is not None:
            clear_layout(child)


def make_card(parent: QWidget | None = None) -> QFrame:
    card = QFrame(parent)
    card.setObjectName("Card")
    card.setFrameShape(QFrame.Shape.StyledPanel)
    card.setFrameShadow(QFrame.Shadow.Raised)
    apply_shadow(card)
    return card


def apply_shadow(widget: QWidget, blur: int = 22, color: str = "#000000", x: int = 0, y: int = 6) -> None:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setColor(QColor(color))
    effect.setOffset(x, y)
    widget.setGraphicsEffect(effect)


def make_page_title(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("PageTitle")
    label.setWordWrap(True)
    return label


def make_section_title(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("SectionTitle")
    label.setWordWrap(True)
    return label


def make_muted(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def make_badge(text: str, color_key: str = "gray", object_name: str = "Badge") -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name if object_name != "Badge" else "Badge")
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setMinimumWidth(78)
    color = STATUS_COLORS.get(color_key, STATUS_COLORS["gray"])
    if object_name == "Badge":
        label.setObjectName("Badge")
    # Inline style ensures status color even without re-polishing stylesheet.
    label.setStyleSheet(
        f"QLabel {{ background-color: {_bg(color)}; color: {color}; border: 1px solid {color}; "
        f"border-radius: 10px; padding: 4px 10px; font-weight: 700; }}"
    )
    return label


def _bg(color: str) -> str:
    # subtle dark tint.
    return color + "1A"


def status_badge(status_text: str, color_key: str) -> QLabel:
    object_name = {
        "green": "StatusGreen",
        "yellow": "StatusYellow",
        "red": "StatusRed",
        "gray": "Badge",
    }.get(color_key, "Badge")
    return make_badge(status_text, color_key, object_name)


def stat_card(title: str, value: str, subtitle: str = "") -> QFrame:
    card = make_card()
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(6)

    title_label = QLabel(title)
    title_label.setObjectName("Muted")
    value_label = QLabel(value)
    value_label.setWordWrap(True)
    value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    font = QFont()
    font.setPointSize(15)
    font.setWeight(QFont.Weight.Bold)
    value_label.setFont(font)

    layout.addWidget(title_label)
    layout.addWidget(value_label)
    if subtitle:
        sub = QLabel(subtitle)
        sub.setObjectName("Muted")
        sub.setWordWrap(True)
        layout.addWidget(sub)
    layout.addStretch(1)
    card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return card


def kv_row(key: str, value: str) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 2, 0, 2)
    k = QLabel(key)
    k.setObjectName("Muted")
    k.setMinimumWidth(150)
    v = QLabel(value)
    v.setWordWrap(True)
    v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(k)
    layout.addWidget(v, 1)
    return row


def two_column_grid() -> tuple[QGridLayout, QWidget]:
    host = QWidget()
    grid = QGridLayout(host)
    grid.setSpacing(12)
    grid.setContentsMargins(0, 0, 0, 0)
    return grid, host
