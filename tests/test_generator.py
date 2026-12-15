"""Unit tests for the unique-solution Sudoku puzzle generator."""

import pytest

from sudoku_app.board import SudokuBoard
from sudoku_app.generator import (
    DIFFICULTY_CLUE_RANGES,
    Difficulty,
    generate_full_board,
    generate_puzzle,
)
from sudoku_app.solver import count_solutions, solve_fast


def test_generate_full_board_valid() -> None:
    full = generate_full_board()
    board = SudokuBoard(full)
    assert board.is_complete()
    assert board.clue_count() == 81


@pytest.mark.parametrize(
    "difficulty",
    [
        Difficulty.EASY,
        Difficulty.MEDIUM,
        Difficulty.HARD,
        Difficulty.EXPERT,
    ],
)
def test_generate_puzzle_unique_solution_by_difficulty(difficulty: Difficulty) -> None:
    puzzle = generate_puzzle(difficulty=difficulty, seed=42)
    board = SudokuBoard(puzzle)
    assert board.is_valid()
    assert not board.is_complete()

    clues = board.clue_count()
    min_clues, _ = DIFFICULTY_CLUE_RANGES[difficulty]
    # Clues should be at least min_clues and strictly less than 81
    assert min_clues <= clues < 81

    # Must have a strictly unique solution!
    assert count_solutions(puzzle, limit=2) == 1
    res = solve_fast(puzzle)
    assert res.solved


def test_extreme_preset_puzzle() -> None:
    puzzle = generate_puzzle(Difficulty.EXTREME_PRESET)
    board = SudokuBoard(puzzle)
    assert board.is_valid()
    assert board.clue_count() == 21
    assert count_solutions(puzzle, limit=2) == 1
