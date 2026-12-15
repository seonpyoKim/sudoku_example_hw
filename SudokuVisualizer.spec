# -*- mode: python ; coding: utf-8 -*-
"""Optimized PyInstaller specification for single-file standalone SudokuVisualizer.exe."""

from pathlib import Path
import sys

ROOT = Path(SPECPATH).resolve()

# Bundle essential Conda C++/ctypes runtime DLLs so target Windows PCs need zero pre-installed runtimes
conda_lib_bin = Path(sys.prefix) / "Library" / "bin"
extra_binaries: list[tuple[str, str]] = []
REQUIRED_RUNTIME_DLLS = (
    "ffi-8.dll",
    "ffi.dll",
    "libexpat.dll",
    "msvcp140.dll",
    "msvcp140_1.dll",
    "msvcp140_2.dll",
    "vcruntime140.dll",
    "vcruntime140_1.dll",
)
if conda_lib_bin.exists():
    for dll_name in REQUIRED_RUNTIME_DLLS:
        dll_path = conda_lib_bin / dll_name
        if dll_path.exists():
            extra_binaries.append((str(dll_path), "."))

EXCLUDED_MODULES = [
    # Unused heavy PySide6 / Qt6 modules
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebChannel",
    "PySide6.QtWebSockets",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuick3D",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickWidgets",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtSpatialAudio",
    "PySide6.QtNetwork",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtSql",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
    "PySide6.QtDesigner",
    "PySide6.QtUiTools",
    "PySide6.QtHelp",
    "PySide6.QtDBus",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DAnimation",
    "PySide6.Qt3DExtras",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtGraphs",
    "PySide6.QtBluetooth",
    "PySide6.QtLocation",
    "PySide6.QtNfc",
    "PySide6.QtPositioning",
    "PySide6.QtPrintSupport",
    "PySide6.QtRemoteObjects",
    "PySide6.QtScxml",
    "PySide6.QtSensors",
    "PySide6.QtSerialBus",
    "PySide6.QtSerialPort",
    "PySide6.QtStateMachine",
    "PySide6.QtTest",
    "PySide6.QtTextToSpeech",
    "PySide6.QtXml",
    # Unused stdlib / dev / test packages
    "tkinter",
    "sqlite3",
    "unittest",
    "pytest",
    "_pytest",
    "pygments",
    "pdb",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)] + ([str(conda_lib_bin)] if conda_lib_bin.exists() else []),
    binaries=extra_binaries,
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDED_MODULES,
    noarchive=False,
    optimize=1,
)

# Prune heavy unused Qt DLLs and non-essential Qt plugin directories pulled in by default hooks
UNWANTED_BINARY_PREFIXES = (
    "opengl32sw",
    "d3dcompiler_",
    "qt6opengl",
    "qt6svg",
    "qt6network",
    "qt6qml",
    "qt6quick",
    "qt6pdf",
    "qt6virtualkeyboard",
    "qt6shadertools",
    "avcodec",
    "avformat",
    "avutil",
    "swresample",
    "swscale",
)

ALLOWED_QT_PLUGINS = {
    "qwindows.dll",
    "qoffscreen.dll",
    "qmodernwindowsstyle.dll",
    "qico.dll",
}


def _keep_binary(dest_name: str) -> bool:
    norm = dest_name.replace("/", "\\").lower()
    base = Path(norm).name
    if base.startswith(UNWANTED_BINARY_PREFIXES):
        return False
    if "\\plugins\\" in norm:
        return base in ALLOWED_QT_PLUGINS
    return True


def _keep_data(dest_name: str) -> bool:
    norm = dest_name.replace("/", "\\").lower()
    if "\\translations\\" in norm:
        return False
    return True


a.binaries = TOC([entry for entry in a.binaries if _keep_binary(entry[0])])
a.datas = TOC([entry for entry in a.datas if _keep_data(entry[0])])

pyz = PYZ(a.pure)

ico_file = ROOT / "assets" / "sudoku.ico"
ver_file = ROOT / "packaging" / "version_info.txt"

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SudokuVisualizer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Disabled intentionally to prevent Windows Defender / AV false positives
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Pure GUI executable (no black console window on double-click)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ico_file) if ico_file.exists() else None,
    version=str(ver_file) if ver_file.exists() else None,
)
