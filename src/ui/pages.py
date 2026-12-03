"""Application pages. Unknown hardware -> Unavailable; no faked data."""
from __future__ import annotations

from typing import Callable, cast

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QFont, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QStyleFactory,
    QPalette,
)

from src.ai.ai_engine import (
    ACTUAL_PERFORMANCE_NOTE,
    CATALOG_DISCLAIMER,
    CompatibilityStatus,
    assess_performance,
    compatible_models,
    models_in_category,
)
from src.core.config import (
    APP_DISPLAY_VERSION,
    APP_NAME,
    APP_TITLE,
    APP_VERSION,
    CONFIG_NAME,
    CONFIG_SECTION,
    DEFAULT_LANGUAGE,
    REFRESH_DEFAULT_MS,
    REFRESH_MAX_MS,
    REFRESH_MIN_MS,
    SETTINGS_DARK_THEME,
    SETTINGS_GROUP,
    SETTINGS_LANGUAGE,
    SETTINGS_REFRESH_MS,
    SETTINGS_SHOW_UNKNOWN,
    SUPPORTED_LANGUAGES,
    SUPPORTED_OS,
    UNAVAILABLE,
    assets_dir,
)
from src.core.formatting import format_bytes, format_gb, format_mhz, format_percent, or_unavailable
from src.core.theme import apply_language, apply_theme
from src.hardware.hardware import GPUInfo, HardwareSnapshot
from src.ui.ui_components import (
    clear_layout,
    kv_row,
    make_badge,
    make_card,
    make_muted,
    make_page_title,
    make_section_title,
    stat_card,
    status_badge,
)

from PySide6.QtCore import QSettings


# ---------------- Dashboard ----------------
class DashboardPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(22, 20, 22, 20)
        self.root.setSpacing(14)
        self.root.addWidget(make_page_title("Dashboard"))
        self.root.addWidget(make_muted("Real read-only Windows hardware scan. Unknown = Unavailable. Live where supported. No faked data."))
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(14)
        self.root.addWidget(self.grid_host)
        self.root.addStretch(1)
        self._render(None)

    def set_snapshot(self, snap: HardwareSnapshot | None) -> None:
        self._render(snap)

    def _render(self, snap: HardwareSnapshot | None) -> None:
        clear_layout(self.grid)
        cpu = snap.cpu if snap else None
        ram = snap.ram if snap else None
        gpu = snap.primary_gpu() if snap else None
        stor = snap.primary_storage() if snap else None
        system = snap.system if snap else None

        # CPU card
        cpu_card = make_card()
        cl = QVBoxLayout(cpu_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(5)
        cl.addWidget(make_section_title("CPU"))
        cl.addWidget(kv_row("CPU name", or_unavailable(cpu.name if cpu else None)))
        cl.addWidget(kv_row("Manufacturer", or_unavailable(cpu.manufacturer if cpu else None)))
        cl.addWidget(kv_row("Cores", or_unavailable(cpu.cores if cpu else None)))
        cl.addWidget(kv_row("Threads", or_unavailable(cpu.threads if cpu else None)))
        cl.addWidget(kv_row("CPU usage", format_percent(cpu.usage_percent if cpu else None, 0)))
        cl.addWidget(kv_row("CPU frequency", format_mhz(cpu.frequency_mhz if cpu else None, 0)))
        cl.addWidget(_percent_bar("CPU", cpu.usage_percent if cpu else None))
        cl.addStretch(1)

        # RAM card
        ram_card = make_card()
        rl = QVBoxLayout(ram_card)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(5)
        rl.addWidget(make_section_title("RAM"))
        rl.addWidget(kv_row("Total RAM", format_bytes(ram.total_bytes if ram else None)))
        rl.addWidget(kv_row("Used RAM", format_bytes(ram.used_bytes if ram else None)))
        rl.addWidget(kv_row("Available RAM", format_bytes(ram.available_bytes if ram else None)))
        rl.addWidget(kv_row("RAM usage", format_percent(ram.usage_percent if ram else None, 0)))
        rl.addWidget(_percent_bar("RAM", ram.usage_percent if ram else None))
        rl.addStretch(1)

        # GPU card
        gpu_card = make_card()
        gl = QVBoxLayout(gpu_card)
        gl.setContentsMargins(16, 14, 16, 14)
        gl.setSpacing(5)
        gl.addWidget(make_section_title("GPU"))
        if gpu is None:
            gl.addWidget(make_muted("No GPU detected. GPU fields shown as Unavailable. Works without NVIDIA."))
        gl.addWidget(kv_row("GPU name", or_unavailable(gpu.name if gpu else None)))
        gl.addWidget(kv_row("GPU manufacturer", or_unavailable(gpu.manufacturer if gpu else None)))
        gl.addWidget(kv_row("Dedicated VRAM", format_bytes(gpu.dedicated_vram_bytes if gpu else None)))
        gl.addWidget(kv_row("Shared GPU memory", format_bytes(gpu.shared_memory_bytes if gpu else None)))
        gl.addWidget(kv_row("GPU usage", format_percent(gpu.usage_percent if gpu else None, 0)))
        gl.addWidget(_percent_bar("GPU", gpu.usage_percent if gpu else None))
        gl.addStretch(1)

        # Storage card
        st_card = make_card()
        sl = QVBoxLayout(st_card)
        sl.setContentsMargins(16, 14, 16, 14)
        sl.setSpacing(5)
        sl.addWidget(make_section_title("Storage"))
        sl.addWidget(kv_row("Available disk", format_bytes(stor.free_bytes if stor else None)))
        sl.addWidget(kv_row("Total capacity", format_bytes(stor.total_bytes if stor else None)))
        sl.addWidget(kv_row("Disk usage", format_percent(stor.usage_percent if stor else None, 0)))
        sl.addWidget(kv_row("Volume", or_unavailable(stor.mountpoint if stor else None)))
        sl.addWidget(_percent_bar("Disk", stor.usage_percent if stor else None))
        sl.addStretch(1)

        # OS card
        os_card = make_card()
        ol = QVBoxLayout(os_card)
        ol.setContentsMargins(16, 14, 16, 14)
        ol.setSpacing(5)
        ol.addWidget(make_section_title("Operating system"))
        ol.addWidget(kv_row("OS", or_unavailable(system.os_name if system else None)))
        ol.addWidget(kv_row("Version", or_unavailable(system.os_version if system else None)))
        ol.addWidget(kv_row("Build", or_unavailable(system.os_build if system else None)))
        ol.addWidget(kv_row("Architecture", or_unavailable(system.architecture if system else None)))
        ol.addStretch(1)

        # Scan meta
        meta_card = make_card()
        ml = QVBoxLayout(meta_card)
        ml.setContentsMargins(16, 14, 16, 14)
        ml.addWidget(make_section_title("Scan"))
        ml.addWidget(kv_row("Updated", or_unavailable(snap.timestamp if snap else None)))
        warnings = snap.warnings if snap else []
        ml.addWidget(kv_row("Notes", str(len(warnings)) if snap else UNAVAILABLE))
        if warnings:
            ml.addWidget(make_muted("; ".join(warnings[:3])))
        ml.addStretch(1)

        self.grid.addWidget(cpu_card, 0, 0)
        self.grid.addWidget(ram_card, 0, 1)
        self.grid.addWidget(gpu_card, 1, 0)
        self.grid.addWidget(st_card, 1, 1)
        self.grid.addWidget(os_card, 2, 0)
        self.grid.addWidget(meta_card, 2, 1)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)


def _percent_bar(label: str, value: float | int | None) -> QProgressBar:
    bar = QProgressBar()
    bar.setRange(0, 100)
    if value is None:
        bar.setValue(0)
        bar.setFormat(f"{label}: Unavailable")
        bar.setStyleSheet("QProgressBar::chunk { background-color: #94a3b8; }")
    else:
        num = max(0.0, min(100.0, float(value)))
        bar.setValue(int(round(num)))
        bar.setFormat(f"{label}: {num:.0f}%")
    bar.setMinimumHeight(14)
    return bar


# ---------------- Hardware Information ----------------
class HardwareInfoPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)
        root.addWidget(make_page_title("Hardware Information"))
        root.addWidget(make_muted("Detailed real read-only scan. Unknown/unsupported -> Unavailable. No sensor crash."))

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Category", "Property", "Value"])
        _configure_table(self.table)
        root.addWidget(self.table, 1)

        self.warnings_label = make_muted("")
        root.addWidget(self.warnings_label)
        self._set_rows(None)

    def set_snapshot(self, snap: HardwareSnapshot | None) -> None:
        self._set_rows(snap)

    def _set_rows(self, snap: HardwareSnapshot | None) -> None:
        rows: list[tuple[str, str, str]] = []
        cpu = snap.cpu if snap else None
        ram = snap.ram if snap else None
        system = snap.system if snap else None

        rows += [
            ("CPU", "CPU name", or_unavailable(cpu.name if cpu else None)),
            ("CPU", "Manufacturer", or_unavailable(cpu.manufacturer if cpu else None)),
            ("CPU", "Cores", or_unavailable(cpu.cores if cpu else None)),
            ("CPU", "Threads", or_unavailable(cpu.threads if cpu else None)),
            ("CPU", "CPU usage", format_percent(cpu.usage_percent if cpu else None, 0)),
            ("CPU", "CPU frequency", format_mhz(cpu.frequency_mhz if cpu else None, 0)),
            ("CPU", "Max frequency", format_mhz(cpu.max_frequency_mhz if cpu else None, 0)),
            ("CPU", "Architecture", or_unavailable(cpu.architecture if cpu else None)),
            ("RAM", "Total", format_bytes(ram.total_bytes if ram else None)),
            ("RAM", "Used", format_bytes(ram.used_bytes if ram else None)),
            ("RAM", "Available", format_bytes(ram.available_bytes if ram else None)),
            ("RAM", "Usage", format_percent(ram.usage_percent if ram else None, 0)),
        ]

        gpus = snap.gpus if snap else []
        if not gpus:
            rows.append(("GPU", "GPU", "No GPU detected / Unavailable"))
        for i, g in enumerate(gpus, 1):
            rows += _gpu_rows(g, i)

        vols = snap.storage if snap else []
        if not vols:
            rows.append(("Storage", "Volumes", UNAVAILABLE))
        for v in vols:
            rows += [
                ("Storage", f"Volume {or_unavailable(v.mountpoint)}", or_unavailable(v.device)),
                ("Storage", "File system", or_unavailable(v.fstype)),
                ("Storage", "Total capacity", format_bytes(v.total_bytes)),
                ("Storage", "Used", format_bytes(v.used_bytes)),
                ("Storage", "Available", format_bytes(v.free_bytes)),
                ("Storage", "Usage", format_percent(v.usage_percent, 0)),
            ]

        rows += [
            ("System", "OS", or_unavailable(system.os_name if system else None)),
            ("System", "Version", or_unavailable(system.os_version if system else None)),
            ("System", "Build", or_unavailable(system.os_build if system else None)),
            ("System", "Architecture", or_unavailable(system.architecture if system else None)),
            ("System", "Hostname", or_unavailable(system.hostname if system else None)),
            ("System", "Manufacturer", or_unavailable(system.system_manufacturer if system else None)),
            ("System", "Model", or_unavailable(system.system_model if system else None)),
            ("System", "Platform", or_unavailable(system.platform_name if system else None)),
            ("Scan", "Updated", or_unavailable(snap.timestamp if snap else None)),
        ]

        _fill_table(self.table, rows)
        warnings = snap.warnings if snap else []
        self.warnings_label.setText("Notes: " + "; ".join(warnings) if warnings else "Notes: none. Unknown shown as Unavailable.")


def _gpu_rows(g: GPUInfo, i: int) -> list[tuple[str, str, str]]:
    cat = f"GPU {i}"
    return [
        (cat, "GPU name", or_unavailable(g.name)),
        (cat, "GPU manufacturer", or_unavailable(g.manufacturer)),
        (cat, "Dedicated VRAM", format_bytes(g.dedicated_vram_bytes)),
        (cat, "Shared GPU memory", format_bytes(g.shared_memory_bytes)),
        (cat, "GPU usage", format_percent(g.usage_percent, 0)),
        (cat, "Memory used", format_bytes(g.memory_used_bytes)),
        (cat, "Memory total", format_bytes(g.memory_total_bytes)),
        (cat, "Driver", or_unavailable(g.driver_version)),
        (cat, "Video processor", or_unavailable(g.video_processor)),
        (cat, "Source", or_unavailable(g.source)),
    ]


def _configure_table(table: QTableWidget) -> None:
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(True)
    table.setShowGrid(True)
    table.verticalHeader().setVisible(False)
    header = table.horizontalHeader()
    header.setStretchLastSection(True)
    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)


def _fill_table(table: QTableWidget, rows: list[tuple[str, ...]]) -> None:
    table.setSortingEnabled(False)
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            item = QTableWidgetItem(str(text))
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            table.setItem(r, c, item)
    table.resizeColumnsToContents()
    table.horizontalHeader().setStretchLastSection(True)
    table.setSortingEnabled(True)


def _set_status_item(table: QTableWidget, r: int, c: int, text: str, color: str) -> None:
    item = QTableWidgetItem(text)
    item.setForeground(QBrush(QColor(color)))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
    table.setItem(r, c, item)


# ---------------- AI Model Checker ----------------
class AiModelCheckerPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.snapshot: HardwareSnapshot | None = None
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)
        root.addWidget(make_page_title("AI Model Checker"))
        root.addWidget(make_muted(CATALOG_DISCLAIMER + " " + ACTUAL_PERFORMANCE_NOTE))

        # Summary counts
        self.summary = QHBoxLayout()
        self.summary_green = make_badge("Compatible: 0", "green")
        self.summary_yellow = make_badge("May run slowly: 0", "yellow")
        self.summary_red = make_badge("Not recommended: 0", "red")
        self.summary_gray = make_badge("Unknown: 0", "gray")
        for w in (self.summary_green, self.summary_yellow, self.summary_red, self.summary_gray):
            self.summary.addWidget(w)
        self.summary.addStretch(1)
        root.addLayout(self.summary)

        # Filters
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search model/family…")
        self.search.textChanged.connect(self._rebuild)
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Compatible", "May run slowly", "Not recommended", "Unknown"])
        self.filter_combo.currentTextChanged.connect(self._rebuild)
        self.family_combo = QComboBox()
        self.family_combo.addItems(["All families", "Llama", "Mistral", "Qwen", "Gemma", "Phi"])
        self.family_combo.currentTextChanged.connect(self._rebuild)
        filters.addWidget(QLabel("Search:"))
        filters.addWidget(self.search, 1)
        filters.addWidget(QLabel("Status:"))
        filters.addWidget(self.filter_combo)
        filters.addWidget(QLabel("Family:"))
        filters.addWidget(self.family_combo)
        root.addLayout(filters)

        cols = ["Model", "Family", "Size (GB)", "Quantization", "Required RAM", "Required VRAM", "Est. memory", "Est. performance", "Status"]
        self.table = QTableWidget(0, len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        _configure_table(self.table)
        root.addWidget(self.table, 1)

        self.note = make_muted("Compatible / May run slowly / Not recommended are estimates. Not guaranteed. No measured benchmark.")
        root.addWidget(self.note)
        self._rebuild()

    def set_snapshot(self, snap: HardwareSnapshot | None) -> None:
        self.snapshot = snap
        self._rebuild()

    def _rebuild(self) -> None:
        results = compatible_models(self.snapshot)
        self.summary_green.setText(f"Compatible: {len(models_in_category(self.snapshot, CompatibilityStatus.COMPATIBLE))}")
        self.summary_yellow.setText(f"May run slowly: {len(models_in_category(self.snapshot, CompatibilityStatus.MAY_RUN_SLOWLY))}")
        self.summary_red.setText(f"Not recommended: {len(models_in_category(self.snapshot, CompatibilityStatus.NOT_RECOMMENDED))}")
        self.summary_gray.setText(f"Unknown: {len(models_in_category(self.snapshot, CompatibilityStatus.UNKNOWN))}")

        query = self.search.text().strip().lower()
        status_filter = self.filter_combo.currentText()
        family_filter = self.family_combo.currentText()

        filtered = []
        for r in results:
            if query and query not in (r.model.name + " " + r.model.family + " " + r.model.quantization).lower():
                continue
            if status_filter != "All" and r.status.value != status_filter:
                continue
            if family_filter != "All families" and r.model.family != family_filter:
                continue
            filtered.append(r)

        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(filtered))
        color_map = {
            CompatibilityStatus.COMPATIBLE: "#22c55e",
            CompatibilityStatus.MAY_RUN_SLOWLY: "#facc15",
            CompatibilityStatus.NOT_RECOMMENDED: "#ef4444",
            CompatibilityStatus.UNKNOWN: "#94a3b8",
        }
        for row, r in enumerate(filtered):
            m = r.model
            values = [
                m.name + (" [SAMPLE]" if m.sample else ""),
                m.family,
                f"~{m.model_size_gb:.1f}",
                m.quantization,
                f"~{r.required_ram_gb:.0f} GB",
                "None" if r.required_vram_gb <= 0 else f"~{r.required_vram_gb:.0f} GB",
                f"~{r.estimated_memory_gb:.1f} GB",
                r.estimated_performance,
            ]
            for c, text in enumerate(values):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table.setItem(row, c, item)
            _set_status_item(self.table, row, len(values), r.status.value, color_map[r.status])
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSortingEnabled(True)


# ---------------- Performance Analysis ----------------
class PerformancePage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.snapshot: HardwareSnapshot | None = None
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)
        root.addWidget(make_page_title("Performance Analysis"))
        root.addWidget(make_muted(ACTUAL_PERFORMANCE_NOTE))

        self.cards = QHBoxLayout()
        self.overall_card = make_card()
        self.cpu_card = make_card()
        self.ram_card = make_card()
        self.gpu_card = make_card()
        self._fill_card(self.overall_card, "Overall hardware assessment", "Unknown", "Unknown", "#94a3b8")
        self._fill_card(self.cpu_card, "CPU suitability", "Unknown", "Unknown", "#94a3b8")
        self._fill_card(self.ram_card, "RAM suitability", "Unknown", "Unknown", "#94a3b8")
        self._fill_card(self.gpu_card, "GPU suitability", "Unknown", "Unknown", "#94a3b8")
        for w in (self.overall_card, self.cpu_card, self.ram_card, self.gpu_card):
            self.cards.addWidget(w)
        root.addLayout(self.cards)

        self.reco = QPlainTextEdit()
        self.reco.setReadOnly(True)
        self.reco.setMinimumHeight(240)
        root.addWidget(make_section_title("AI model recommendations"))
        root.addWidget(self.reco, 1)
        self._render()

    def set_snapshot(self, snap: HardwareSnapshot | None) -> None:
        self.snapshot = snap
        self._render()

    def _render(self) -> None:
        a = assess_performance(self.snapshot)
        color = {"green": "#22c55e", "yellow": "#facc15", "red": "#ef4444", "gray": "#94a3b8"}
        self._fill_card(self.overall_card, "Overall hardware assessment", a.overall_status.value, a.overall_text, color.get(a.overall_color.value, "#94a3b8"))
        self._fill_card(self.cpu_card, "CPU suitability", a.cpu_status.value, a.cpu_text, color.get(a.cpu_color.value, "#94a3b8"))
        self._fill_card(self.ram_card, "RAM suitability", a.ram_status.value, a.ram_text, color.get(a.ram_color.value, "#94a3b8"))
        self._fill_card(self.gpu_card, "GPU suitability", a.gpu_status.value, a.gpu_text, color.get(a.gpu_color.value, "#94a3b8"))
        self.reco.setPlainText("\n".join(f"• {r}" for r in a.recommendations))

    def _fill_card(self, card: QFrame, title: str, status: str, text: str, color: str) -> None:
        # reset
        while card.layout() and card.layout().count():
            item = card.layout().takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        layout = card.layout()
        if layout is None:
            layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        layout.addWidget(make_section_title(title))
        badge = make_badge(status, {"#22c55e": "green", "#facc15": "yellow", "#ef4444": "red"}.get(color, "gray"))
        layout.addWidget(badge)
        lbl = make_muted(text)
        layout.addWidget(lbl)
        layout.addStretch(1)


# ---------------- Settings ----------------
class SettingsPage(QWidget):
    def __init__(self, on_settings_changed: Callable[[], None] | None = None) -> None:
        super().__init__()
        self.on_settings_changed = on_settings_changed
        self.settings = QSettings(CONFIG_NAME, CONFIG_SECTION)
        self.settings.beginGroup(SETTINGS_GROUP)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)
        root.addWidget(make_page_title("Settings"))
        root.addWidget(make_muted("Application information, refresh, dark theme, language. Settings saved locally. No data sent anywhere."))

        card = make_card()
        form = QFormLayout(card)
        form.setContentsMargins(16, 14, 16, 14)
        form.setSpacing(10)

        # App info
        name_label = QLabel(APP_NAME + " " + APP_DISPLAY_VERSION)
        form.addRow("Application", name_label)
        form.addRow("Version", QLabel(APP_VERSION))
        form.addRow("Target", QLabel(" / ".join(SUPPORTED_OS)))

        # Dark theme
        self.dark_check = QCheckBox("Dark theme")
        self.dark_check.setChecked(self.settings.value(SETTINGS_DARK_THEME, True, type=bool))
        self.dark_check.toggled.connect(self._save_and_apply)
        form.addRow("Theme", self.dark_check)

        # Refresh
        self.refresh_spin = QSpinBox()
        self.refresh_spin.setRange(REFRESH_MIN_MS, REFRESH_MAX_MS)
        self.refresh_spin.setSingleStep(100)
        self.refresh_spin.setSuffix(" ms")
        self.refresh_spin.setValue(int(self.settings.value(SETTINGS_REFRESH_MS, REFRESH_DEFAULT_MS, type=int) or REFRESH_DEFAULT_MS))
        self.refresh_spin.valueChanged.connect(self._save_and_apply)
        form.addRow("Refresh interval", self.refresh_spin)

        refresh_btn = QPushButton("Refresh now")
        refresh_btn.clicked.connect(lambda: self.on_settings_changed() if self.on_settings_changed else None)
        form.addRow("Refresh settings", refresh_btn)

        # Unknown
        self.unknown_check = QCheckBox("Show 'Unavailable' for unknown hardware")
        self.unknown_check.setChecked(self.settings.value(SETTINGS_SHOW_UNKNOWN, True, type=bool))
        self.unknown_check.toggled.connect(self._save_and_apply)
        form.addRow("Unknown values", self.unknown_check)

        # Language
        self.lang_combo = QComboBox()
        for code, native, english, flag, rtl in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(f"{flag}  {native}  ({english})", code)
        current = str(self.settings.value(SETTINGS_LANGUAGE, DEFAULT_LANGUAGE, type=str) or DEFAULT_LANGUAGE)
        idx = self.lang_combo.findData(current)
        self.lang_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.lang_combo.currentIndexChanged.connect(self._save_and_apply)
        form.addRow("Language", self.lang_combo)

        root.addWidget(card)
        root.addStretch(1)

        note = make_muted("Language settings if practical: layout direction RTL/LTR updates. UI strings currently English; no fake translations.")
        root.addWidget(note)

    def _save_and_apply(self) -> None:
        self.settings.setValue(SETTINGS_DARK_THEME, self.dark_check.isChecked())
        self.settings.setValue(SETTINGS_REFRESH_MS, self.refresh_spin.value())
        self.settings.setValue(SETTINGS_SHOW_UNKNOWN, self.unknown_check.isChecked())
        code = self.lang_combo.currentData() or DEFAULT_LANGUAGE
        self.settings.setValue(SETTINGS_LANGUAGE, code)
        self.settings.sync()

        app = cast(QApplication, QApplication.instance())
        if app is not None:
            apply_theme(app)
            apply_language(app, str(code))
        if self.on_settings_changed:
            self.on_settings_changed()


# ---------------- About ----------------
class AboutPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        logo = QLabel()
        pixmap = QPixmap(str(assets_dir() / "app_icon.ico"))
        if pixmap.isNull():
            pixmap = QPixmap(str(assets_dir() / "app_icon.svg"))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        header.addWidget(logo)
        title_box = QVBoxLayout()
        title = QLabel(APP_TITLE)
        title.setObjectName("PageTitle")
        title_box.addWidget(title)
        title_box.addWidget(make_muted("Windows 10/11 64-bit · PySide6 · real read-only scan · no faked data"))
        header.addLayout(title_box, 1)
        root.addLayout(header)

        card = make_card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addWidget(make_section_title("About"))
        layout.addWidget(kv_row("Application", APP_NAME))
        layout.addWidget(kv_row("Version", APP_DISPLAY_VERSION + " (" + APP_VERSION + ")"))
        layout.addWidget(kv_row("Target", " / ".join(SUPPORTED_OS)))
        layout.addWidget(kv_row("Technology", "Python 3 + PySide6 + psutil + WMI/CIM + NVIDIA NVML + PyInstaller"))
        layout.addWidget(kv_row("Hardware scanning", "Real read-only. Unknown shown as Unavailable. No sensor crash. No modify/delete."))
        layout.addWidget(kv_row("AI compatibility", "Estimated, not guaranteed. No model pretended tested."))
        layout.addWidget(kv_row("License", "MIT License — see LICENSE"))
        root.addWidget(card)

        honesty = make_card()
        hl = QVBoxLayout(honesty)
        hl.setContentsMargins(16, 14, 16, 14)
        hl.addWidget(make_section_title("Important"))
        hl.addWidget(make_muted(ACTUAL_PERFORMANCE_NOTE))
        hl.addWidget(make_muted(CATALOG_DISCLAIMER))
        hl.addWidget(make_muted("Unknown hardware is shown as Unavailable. Missing GPU, non-NVIDIA, unsupported sensor, or unavailable info never crashes."))
        root.addWidget(honesty)

        btn_row = QHBoxLayout()
        open_readme = QPushButton("Open README")
        open_readme.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(assets_dir().parent / "README.md"))))
        btn_row.addWidget(open_readme)
        btn_row.addStretch(1)
        root.addLayout(btn_row)
        root.addStretch(1)
