"""Entry point for the PySide6 Sudoku Solver & Visualizer GUI application."""

from __future__ import annotations

import argparse
import ctypes
from pathlib import Path
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from sudoku_app.generator import Difficulty
from sudoku_app.ui.icon import create_app_icon
from sudoku_app.ui.main_window import MainWindow

APP_USER_MODEL_ID = "sudoku.fastsolver.visualizer.1.0"


def _configure_windows_app_id() -> None:
    """Register explicit Windows AppUserModelID so the custom icon displays on the taskbar."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            pass


def run_self_test(output_file: str | Path | None = None) -> int:
    """Execute silent standalone verification (used by post-build .exe isolation check)."""
    try:
        app = QApplication.instance() or QApplication([])
        icon = create_app_icon()
        app.setWindowIcon(icon)

        window = MainWindow(initial_difficulty=Difficulty.EXTREME_PRESET)
        window.setWindowIcon(icon)
        window.start_visualization()
        window.finish_instantly()

        if not window.board_widget.board.is_complete():
            raise RuntimeError("Self-test failed: extreme puzzle was not solved completely")

        pixmap = window.grab()
        if pixmap.isNull():
            raise RuntimeError("Self-test failed: rendered window pixmap is null")

        elapsed = window._last_result.elapsed_ms if window._last_result else -1.0
        window.close()
        app.processEvents()

        if output_file is not None:
            Path(output_file).write_text(
                f"PASS elapsed_ms={elapsed:.3f}\n",
                encoding="utf-8",
            )
        return 0
    except Exception as exc:
        if output_file is not None:
            Path(output_file).write_text(f"FAIL {exc}\n", encoding="utf-8")
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--self-test-out", type=str, default=None)
    args, qt_rest = parser.parse_known_args(argv if argv is not None else sys.argv[1:])

    _configure_windows_app_id()

    if args.self_test:
        return run_self_test(args.self_test_out)

    app = QApplication([sys.argv[0], *qt_rest])
    app.setApplicationName("Sudoku Fast Solver Visualizer")
    app.setFont(QFont("Malgun Gothic", 10))
    icon = create_app_icon()
    app.setWindowIcon(icon)

    window = MainWindow(initial_difficulty=Difficulty.HARD)
    window.setWindowIcon(icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
