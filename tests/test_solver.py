"""Unit tests for SudokuBoard and the Bitmask Constraint Propagation + MRV Solver."""

from sudoku_app.board import SudokuBoard, mask_to_digits
from sudoku_app.solver import (
    StepType,
    count_solutions,
    solve_fast,
    solve_with_steps,
)

EASY_PUZZLE = (
    "530070000"
    "600195000"
    "098000060"
    "800060003"
    "400803001"
    "700020006"
    "060000280"
    "000419005"
    "000080079"
)

# Arto Inkala's famous "World's Hardest Sudoku" (2012)
INKALA_HARDEST = (
    "800000000"
    "003600000"
    "070090200"
    "050007000"
    "000045700"
    "000100030"
    "001000068"
    "008500010"
    "090000400"
)


def test_board_conflicts_and_candidates() -> None:
    board = SudokuBoard(EASY_PUZZLE)
    assert board.is_valid()
    assert not board.is_complete()
    assert not board.set_value(0, 0, 9)  # (0, 0) is a locked given cell

    # Candidate check on (0, 2): Row has 5,3,7; Col has 8,6; Box has 5,3,6,9,8 -> {1, 2, 4}
    masks = board.get_candidates_masks()
    assert mask_to_digits(masks[2]) == [1, 2, 4]

    # Introduce conflict at (0, 2) by placing 5 (already at (0, 0))
    assert board.set_value(0, 2, 5)
    conflicts = board.find_conflicts()
    assert (0, 0) in conflicts and (0, 2) in conflicts
    assert not board.is_valid()

    board.reset_to_given()
    assert board.is_valid()
    assert board.grid[0][2] == 0


def test_solve_easy_pure_propagation() -> None:
    result = solve_fast(EASY_PUZZLE)
    assert result.solved
    assert result.solution is not None
    assert result.guesses == 0  # Easy puzzle solved purely via Naked/Hidden Singles!
    assert result.backtracks == 0
    assert result.elapsed_ms < 20.0

    solved_board = SudokuBoard(result.solution)
    assert solved_board.is_complete()
    assert count_solutions(EASY_PUZZLE, limit=2) == 1


def test_solve_arto_inkala_hardest_and_speed() -> None:
    result, steps = solve_with_steps(INKALA_HARDEST)
    assert result.solved
    assert result.solution is not None
    assert result.elapsed_ms < 50.0  # Typically ~1-3 ms in Python
    assert result.guesses > 0
    assert any(s.step_type == StepType.PROPAGATE for s in steps)
    assert any(s.step_type == StepType.GUESS for s in steps)
    assert any(s.step_type == StepType.BACKTRACK for s in steps)

    # Replay every single SolveStep cell-by-cell on a fresh board and verify exact match!
    replay = SudokuBoard(INKALA_HARDEST)
    for step in steps:
        assert replay.set_value(step.row, step.col, step.value)
        assert replay.to_flat() == step.board_snapshot

    assert replay.is_complete()
    assert replay.grid == result.solution
    assert count_solutions(INKALA_HARDEST, limit=2) == 1


def test_reject_conflicting_and_unsolvable_boards() -> None:
    # Duplicate 5 in row 0
    bad_conflict = "55" + "0" * 79
    res_conflict = solve_fast(bad_conflict)
    assert not res_conflict.solved
    assert res_conflict.solution is None

    # Valid initial clues, but cell (0, 8) has zero legal digits (1..8 in row, 9 in col)
    unsolvable = (
        "123456780"
        "000000009"
        "000000000"
        "000000000"
        "000000000"
        "000000000"
        "000000000"
        "000000000"
        "000000000"
    )
    res_unsolvable = solve_fast(unsolvable)
    assert not res_unsolvable.solved
    assert count_solutions(unsolvable, limit=2) == 0


def test_multiple_solutions_counted() -> None:
    empty_board = "0" * 81
    assert count_solutions(empty_board, limit=2) == 2
