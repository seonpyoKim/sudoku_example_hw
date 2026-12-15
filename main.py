"""Entry point for the PySide6 Sudoku Solver & Visualizer GUI application."""

from __future__ import annotations

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from sudoku_app.generator import Difficulty
from sudoku_app.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Sudoku Fast Solver Visualizer")
    default_font = QFont("Malgun Gothic", 10)
    app.setFont(default_font)

    window = MainWindow(initial_difficulty=Difficulty.HARD)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
