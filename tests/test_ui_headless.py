"""Headless Qt GUI integration tests for SudokuBoardWidget and MainWindow."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
import pytest

from sudoku_app.generator import Difficulty
from sudoku_app.ui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app  # type: ignore[return-value]


def test_main_window_generation_and_step_visualization(qapp: QApplication) -> None:
    window = MainWindow(initial_difficulty=Difficulty.EASY)
    window.show()
    qapp.processEvents()

    assert window.board_widget.board.is_valid()
    assert not window.board_widget.board.is_complete()

    # Start visualization, pause, step once, then finish instantly
    window.start_visualization()
    assert window._is_playing
    assert len(window._steps) > 0

    window.toggle_pause()
    assert not window._is_playing
    assert window.step_btn.isEnabled()

    window.step_once()
    assert window._step_index == 1

    # Grab a rendered frame to ensure paintEvent executes cleanly without exceptions
    pixmap = window.grab()
    assert not pixmap.isNull()

    window.finish_instantly()
    assert window.board_widget.board.is_complete()
    assert window.solve_btn.isEnabled()
    window.close()


def test_custom_board_input_and_extreme_preset_visualization(qapp: QApplication) -> None:
    window = MainWindow(initial_difficulty=Difficulty.EXTREME_PRESET)
    window.show()
    qapp.processEvents()

    assert window.board_widget.board.clue_count() == 21
    window.start_visualization()
    window.finish_instantly()
    assert window.board_widget.board.is_complete()

    # Test clearing to empty board and inputting conflicting digits
    window.clear_board_all()
    assert window.board_widget.board.clue_count() == 0
    window.board_widget.selected = (0, 0)
    window.board_widget.input_digit(7)
    window.board_widget.selected = (0, 4)
    window.board_widget.input_digit(7)

    assert not window.board_widget.board.is_valid()
    window.start_visualization()
    # Should refuse to solve conflicting board
    assert not window.board_widget.board.is_complete()
    window.close()


def test_app_icon_and_self_test_mode(qapp: QApplication, tmp_path) -> None:
    from main import main as app_main
    from sudoku_app.ui.icon import create_app_icon, save_multi_size_ico

    icon = create_app_icon()
    assert not icon.isNull()

    ico_path = save_multi_size_ico(tmp_path / "sudoku.ico")
    raw = ico_path.read_bytes()
    # ICO magic header: reserved=0 (2B), type=1 (2B), image_count=5 (2B)
    assert raw[:6] == b"\x00\x00\x01\x00\x05\x00"

    out_txt = tmp_path / "selftest.txt"
    rc = app_main(["--self-test", "--self-test-out", str(out_txt)])
    assert rc == 0
    assert out_txt.read_text(encoding="utf-8").startswith("PASS")

