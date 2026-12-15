"""Generate the multi-resolution Windows .ico file (assets/sudoku.ico) for PyInstaller."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from PySide6.QtGui import QGuiApplication

from sudoku_app.ui.icon import save_multi_size_ico


def main() -> int:
    _app = QGuiApplication.instance() or QGuiApplication([])
    ico_path = save_multi_size_ico(ROOT_DIR / "assets" / "sudoku.ico")
    size_kb = ico_path.stat().st_size / 1024.0
    print(f"Generated icon: {ico_path} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
