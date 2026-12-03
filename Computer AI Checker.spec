# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onefile windowed Windows build -> dist\Computer AI Checker.exe"""
from __future__ import annotations

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path.cwd()
NAME = "Computer AI Checker"

block_cipher = None

a = Analysis(
    [str(ROOT / "app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "assets"), "assets"),
    ] + collect_data_files("PySide6", includes=["*.dll", "*.pyd"]),
    hiddenimports=[
        "PySide6",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PySide6.QtSvg",
        "PySide6.QtNetwork",
        "psutil",
        "wmi",
        "win32com",
        "win32com.client",
        "win32api",
        "win32con",
        "pythoncom",
        "pywintypes",
        "win32timezone",
        "pynvml",
        "src",
        "src.core",
        "src.core.config",
        "src.core.formatting",
        "src.core.theme",
        "src.hardware",
        "src.hardware.hardware",
        "src.ai",
        "src.ai.ai_engine",
        "src.ui",
        "src.ui.main_window",
        "src.ui.pages",
        "src.ui.ui_components",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "PIL.ImageTk"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name=NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_architecture="x86_64",
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "app_icon.ico"),
    version="version_info.txt",
    manifest=None,
    uac_admin=False,
    uac_uiaccess=False,
)
