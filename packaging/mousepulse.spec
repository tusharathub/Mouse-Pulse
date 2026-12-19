# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onedir build specification for MousePulse."""

from pathlib import Path

ROOT_DIR = Path(SPECPATH).parent
SRC_DIR = ROOT_DIR / "src"

a = Analysis(
    [str(SRC_DIR / "mousepulse" / "__main__.py")],
    pathex=[str(SRC_DIR)],
    binaries=[],
    datas=[(str(SRC_DIR / "mousepulse" / "ui" / "assets"), "mousepulse/ui/assets")],
    hiddenimports=[
        "pyqtgraph",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtQuick",
        "PySide6.QtQml",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DRender",
        "PySide6.QtMultimedia",
        "PySide6.QtBluetooth",
        "PySide6.QtNfc",
        "PySide6.QtPositioning",
        "PySide6.QtSensors",
        "PySide6.QtSerialPort",
        "PySide6.QtSql",
        "tkinter",
        "matplotlib",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MousePulse",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(Path(SPECPATH) / "mousepulse.ico"),
    manifest=str(Path(SPECPATH) / "mousepulse.manifest"),
    version=str(Path(SPECPATH) / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="MousePulse",
)
