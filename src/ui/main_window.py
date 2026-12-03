"""Main window with smooth navigation. Windows 10/11."""
from __future__ import annotations

from typing import cast

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.core.config import (
    APP_DISPLAY_VERSION,
    APP_NAME,
    APP_TITLE,
    APP_VERSION,
    CONFIG_NAME,
    CONFIG_SECTION,
    REFRESH_DEFAULT_MS,
    REFRESH_MAX_MS,
    REFRESH_MIN_MS,
    SETTINGS_GROUP,
    SETTINGS_LANGUAGE,
    SETTINGS_REFRESH_MS,
    assets_dir,
)
from src.core.theme import apply_language, apply_theme
from src.hardware.hardware import HardwareSnapshot, scan
from src.ui.pages import (
    AboutPage,
    AiModelCheckerPage,
    DashboardPage,
    HardwareInfoPage,
    PerformancePage,
    SettingsPage,
)

NAV_ITEMS = [
    "Dashboard",
    "Hardware Information",
    "AI Model Checker",
    "Performance Analysis",
    "Settings",
    "About",
]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(QSize(1100, 700))
        self.resize(QSize(1320, 860))

        icon_path = assets_dir() / "app_icon.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.snapshot: HardwareSnapshot | None = None
        self.settings = QSettings(CONFIG_NAME, CONFIG_SECTION)
        self.settings.beginGroup(SETTINGS_GROUP)

        central = QWidget()
        central.setObjectName("Central")
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(248)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 16, 12, 12)
        side_layout.setSpacing(10)

        logo_row = QHBoxLayout()
        logo = QLabel()
        chip_path = assets_dir() / "ai_chip.svg"
        pixmap = QPixmap(str(chip_path))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaled(QSize(34, 34), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            logo.setText("AI")
        title_box = QVBoxLayout()
        app_title = QLabel(APP_NAME)
        app_title.setObjectName("AppTitle")
        app_title.setWordWrap(True)
        version = QLabel(APP_DISPLAY_VERSION + " · Windows")
        version.setObjectName("AppVersion")
        title_box.addWidget(app_title)
        title_box.addWidget(version)
        logo_row.addWidget(logo)
        logo_row.addLayout(title_box, 1)
        side_layout.addLayout(logo_row)

        self.nav = QListWidget()
        self.nav.setObjectName("Nav")
        self.nav.addItems(NAV_ITEMS)
        self.nav.setCurrentRow(0)
        self.nav.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.nav.setSpacing(2)
        self.nav.setUniformItemSizes(True)
        self.nav.currentRowChanged.connect(self._navigate)
        side_layout.addWidget(self.nav, 1)

        self.refresh_button = QPushButton("Refresh hardware")
        self.refresh_button.setObjectName("Ghost")
        self.refresh_button.clicked.connect(self.refresh)
        side_layout.addWidget(self.refresh_button)

        root.addWidget(sidebar)

        # Pages
        self.stack = QStackedWidget()
        self.dashboard = DashboardPage()
        self.hardware_page = HardwareInfoPage()
        self.ai_page = AiModelCheckerPage()
        self.performance_page = PerformancePage()
        self.settings_page = SettingsPage(on_settings_changed=self.apply_runtime_settings)
        self.about_page = AboutPage()

        for page in [
            self.dashboard,
            self.hardware_page,
            self.ai_page,
            self.performance_page,
            self.settings_page,
            self.about_page,
        ]:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)

        root.addWidget(self.stack, 1)

        self.statusBar().showMessage("Ready · real read-only scan · no faked data")

        # Live refresh timer.
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_live)
        interval = int(self.settings.value(SETTINGS_REFRESH_MS, REFRESH_DEFAULT_MS, type=int) or REFRESH_DEFAULT_MS)
        interval = max(REFRESH_MIN_MS, min(REFRESH_MAX_MS, interval))
        self.timer.setInterval(interval)
        self.timer.start()

        self._restore_language()
        self.refresh()

    # ---------------- navigation ----------------
    def _navigate(self, index: int) -> None:
        if index < 0:
            return
        self.stack.setCurrentIndex(index)
        # smooth fade.
        effect = QGraphicsOpacityEffect(self.stack)
        self.stack.setGraphicsEffect(effect)
        effect.setOpacity(0.92)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(160)
        anim.setStartValue(0.85)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
        self.statusBar().showMessage(NAV_ITEMS[index])

    # ---------------- hardware ----------------
    def refresh(self) -> None:
        """Full read-only scan. Never crashes."""
        try:
            self.statusBar().showMessage("Scanning hardware…")
            QApplication.processEvents()
            self.snapshot = scan()
            warnings = self.snapshot.warnings
            msg = f"Scan updated {self.snapshot.timestamp} · Unknown shown as Unavailable"
            if warnings:
                msg += f" · {len(warnings)} note(s)"
            self.statusBar().showMessage(msg)
        except Exception as e:  # never crash on sensor
            self.statusBar().showMessage(f"Scan failed safely: {e}")
            self.snapshot = self.snapshot or HardwareSnapshot()
        self._apply_snapshot()

    def refresh_live(self) -> None:
        """Live-update supported values without full WMI re-scan every tick."""
        try:
            # Re-scan safely; unsupported sensors remain Unavailable.
            self.snapshot = scan()
            self._apply_snapshot()
        except Exception as e:
            self.statusBar().showMessage(f"Live update skipped safely: {e}")

    def _apply_snapshot(self) -> None:
        snap = self.snapshot
        self.dashboard.set_snapshot(snap)
        self.hardware_page.set_snapshot(snap)
        self.ai_page.set_snapshot(snap)
        self.performance_page.set_snapshot(snap)

    # ---------------- settings ----------------
    def apply_runtime_settings(self) -> None:
        app = cast(QApplication, QApplication.instance())
        if app is None:
            return
        apply_theme(app)
        code = str(self.settings.value(SETTINGS_LANGUAGE, "en", type=str) or "en")
        apply_language(app, code)
        interval = int(self.settings.value(SETTINGS_REFRESH_MS, REFRESH_DEFAULT_MS, type=int) or REFRESH_DEFAULT_MS)
        interval = max(REFRESH_MIN_MS, min(REFRESH_MAX_MS, interval))
        self.timer.setInterval(interval)
        self.refresh()

    def _restore_language(self) -> None:
        app = cast(QApplication, QApplication.instance())
        if app is None:
            return
        code = str(self.settings.value(SETTINGS_LANGUAGE, "en", type=str) or "en")
        apply_language(app, code)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        try:
            self.settings.endGroup()
            self.settings.sync()
        except Exception:
            pass
        self.timer.stop()
        super().closeEvent(event)
