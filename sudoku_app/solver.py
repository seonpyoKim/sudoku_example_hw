"""Ultra-fast Sudoku solver using 9-bit Bitmask Constraint Propagation + MRV Backtracking.

Combines:
1. O(1) bitwise candidate lookup (~(row_mask | col_mask | box_mask) & 0x1FF)
2. Naked Singles cascade propagation (avail.bit_count() == 1)
3. Hidden Singles bitwise cascade propagation across all 27 units (rows, columns, 3x3 boxes)
4. Minimum Remaining Values (MRV) branching when logical propagation reaches a fixed point

Provides both zero-overhead pure solving (`solve_fast`, `count_solutions`) and full step-trace
generation (`solve_with_steps`) for step-by-step GUI visualization.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import time
from typing import Sequence

from .board import ALL_CANDIDATES_MASK, parse_grid

# Precomputed static lookup tables for 81 cells
CELL_ROW: tuple[int, ...] = tuple(i // 9 for i in range(81))
CELL_COL: tuple[int, ...] = tuple(i % 9 for i in range(81))
CELL_BOX: tuple[int, ...] = tuple((i // 27) * 3 + (i % 9) // 3 for i in range(81))

ROW_UNITS: tuple[tuple[int, ...], ...] = tuple(
    tuple(r * 9 + c for c in range(9)) for r in range(9)
)
COL_UNITS: tuple[tuple[int, ...], ...] = tuple(
    tuple(r * 9 + c for r in range(9)) for c in range(9)
)
BOX_UNITS: tuple[tuple[int, ...], ...] = tuple(
    tuple((br * 3 + dr) * 9 + (bc * 3 + dc) for dr in range(3) for dc in range(3))
    for br in range(3)
    for bc in range(3)
)

ALL_UNITS_WITH_NAMES: tuple[tuple[tuple[int, ...], str], ...] = (
    tuple((u, f"{idx + 1}행") for idx, u in enumerate(ROW_UNITS))
    + tuple((u, f"{idx + 1}열") for idx, u in enumerate(COL_UNITS))
    + tuple((u, f"박스 {idx + 1}") for idx, u in enumerate(BOX_UNITS))
)

ALL_UNITS: tuple[tuple[int, ...], ...] = ROW_UNITS + COL_UNITS + BOX_UNITS


class StepType(Enum):
    """Type of solver visualization event."""

    PROPAGATE = "propagate"  # Deterministic Naked Single or Hidden Single
    GUESS = "guess"          # MRV heuristic branching trial
    BACKTRACK = "backtrack"  # Contradiction detected -> undo cell placement


@dataclass(slots=True)
class SolveStep:
    """Single atomic solver action for GUI visualization."""

    step_type: StepType
    row: int
    col: int
    value: int  # Placed digit 1..9, or 0 when undone via BACKTRACK
    reason: str
    board_snapshot: tuple[int, ...]
    candidates_snapshot: tuple[int, ...]


@dataclass(slots=True)
class SolverResult:
    """Result and telemetry returned by the Bitmask+MRV solver."""

    solved: bool
    solution: list[list[int]] | None
    elapsed_ms: float
    nodes: int
    propagations: int
    guesses: int
    backtracks: int
    message: str = ""


def _init_masks(
    flat_board: list[int],
) -> tuple[list[int], list[int], list[int]] | None:
    """Initialize 9-bit row, col, and box masks. Returns None if initial clues conflict."""
    row_mask = [0] * 9
    col_mask = [0] * 9
    box_mask = [0] * 9

    for idx, val in enumerate(flat_board):
        if val != 0:
            bit = 1 << (val - 1)
            r = CELL_ROW[idx]
            c = CELL_COL[idx]
            b = CELL_BOX[idx]
            if (row_mask[r] | col_mask[c] | box_mask[b]) & bit:
                return None
            row_mask[r] |= bit
            col_mask[c] |= bit
            box_mask[b] |= bit

    return row_mask, col_mask, box_mask


def _snapshot_candidates(
    board: list[int],
    row_mask: list[int],
    col_mask: list[int],
    box_mask: list[int],
) -> tuple[int, ...]:
    """Capture 9-bit candidate bitmasks for all 81 cells."""
    cands = [0] * 81
    for idx in range(81):
        if board[idx] == 0:
            used = row_mask[CELL_ROW[idx]] | col_mask[CELL_COL[idx]] | box_mask[CELL_BOX[idx]]
            cands[idx] = (~used) & ALL_CANDIDATES_MASK
    return tuple(cands)


def solve_fast(
    grid: str | Sequence[Sequence[int]] | Sequence[int],
) -> SolverResult:
    """Solve a Sudoku grid at maximum native speed without visualization overhead."""
    parsed = parse_grid(grid)
    board = [parsed[r][c] for r in range(9) for c in range(9)]

    t0 = time.perf_counter_ns()
    masks = _init_masks(board)
    if masks is None:
        elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        return SolverResult(
            solved=False,
            solution=None,
            elapsed_ms=elapsed_ms,
            nodes=0,
            propagations=0,
            guesses=0,
            backtracks=0,
            message="초기 보드에 중복 숫자(규칙 충돌)가 존재합니다.",
        )

    row_mask, col_mask, box_mask = masks
    undo_trail: list[int] = []
    nodes = 0
    propagations = 0
    guesses = 0
    backtracks = 0

    def place(idx: int, bit: int) -> None:
        board[idx] = bit.bit_length()
        row_mask[CELL_ROW[idx]] |= bit
        col_mask[CELL_COL[idx]] |= bit
        box_mask[CELL_BOX[idx]] |= bit
        undo_trail.append(idx)

    def undo_to(mark: int) -> None:
        while len(undo_trail) > mark:
            idx = undo_trail.pop()
            bit = 1 << (board[idx] - 1)
            board[idx] = 0
            row_mask[CELL_ROW[idx]] ^= bit
            col_mask[CELL_COL[idx]] ^= bit
            box_mask[CELL_BOX[idx]] ^= bit

    def dfs() -> bool:
        nonlocal nodes, propagations, guesses, backtracks
        nodes += 1

        # 1. Iterative Constraint Propagation (Naked Singles + Hidden Singles)
        while True:
            changed = False
            min_cnt = 10
            best_idx = -1
            best_avail = 0

            # Pass A: Naked Singles & MRV tracking
            for idx in range(81):
                if board[idx] == 0:
                    avail = (
                        ~(row_mask[CELL_ROW[idx]] | col_mask[CELL_COL[idx]] | box_mask[CELL_BOX[idx]])
                        & ALL_CANDIDATES_MASK
                    )
                    if avail == 0:
                        return False
                    cnt = avail.bit_count()
                    if cnt == 1:
                        place(idx, avail)
                        propagations += 1
                        changed = True
                    elif cnt < min_cnt:
                        min_cnt = cnt
                        best_idx = idx
                        best_avail = avail

            if changed:
                continue

            if best_idx == -1:
                return True  # All 81 cells filled validly!

            # Pass B: Hidden Singles across 27 units
            for unit in ALL_UNITS:
                once = 0
                multi = 0
                for idx in unit:
                    if board[idx] == 0:
                        avail = (
                            ~(
                                row_mask[CELL_ROW[idx]]
                                | col_mask[CELL_COL[idx]]
                                | box_mask[CELL_BOX[idx]]
                            )
                            & ALL_CANDIDATES_MASK
                        )
                        multi |= once & avail
                        once |= avail

                singles = once & ~multi
                if singles:
                    for idx in unit:
                        if board[idx] == 0:
                            avail = (
                                ~(
                                    row_mask[CELL_ROW[idx]]
                                    | col_mask[CELL_COL[idx]]
                                    | box_mask[CELL_BOX[idx]]
                                )
                                & ALL_CANDIDATES_MASK
                            )
                            hit = avail & singles
                            if hit:
                                if hit.bit_count() > 1:
                                    return False  # Two distinct hidden singles forced into one cell
                                place(idx, hit)
                                propagations += 1
                                changed = True
                                singles ^= hit
                                if not singles:
                                    break

            if not changed:
                break

        # 2. MRV Branching on cell `best_idx` with fewest remaining candidates (`min_cnt`)
        avail = best_avail
        while avail:
            bit = avail & -avail
            avail ^= bit
            branch_mark = len(undo_trail)
            guesses += 1
            place(best_idx, bit)
            if dfs():
                return True
            backtracks += 1
            undo_to(branch_mark)

        return False

    solved = dfs()
    elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

    if not solved:
        return SolverResult(
            solved=False,
            solution=None,
            elapsed_ms=elapsed_ms,
            nodes=nodes,
            propagations=propagations,
            guesses=guesses,
            backtracks=backtracks,
            message="유효한 해답이 존재하지 않는 스도쿠 보드입니다.",
        )

    solution_grid = [board[r * 9 : (r + 1) * 9] for r in range(9)]
    return SolverResult(
        solved=True,
        solution=solution_grid,
        elapsed_ms=elapsed_ms,
        nodes=nodes,
        propagations=propagations,
        guesses=guesses,
        backtracks=backtracks,
        message="풀이 완료",
    )


def solve_with_steps(
    grid: str | Sequence[Sequence[int]] | Sequence[int],
) -> tuple[SolverResult, list[SolveStep]]:
    """Measure pure solve speed via `solve_fast` and record step-by-step visualization trace."""
    fast_result = solve_fast(grid)
    if not fast_result.solved:
        return fast_result, []

    parsed = parse_grid(grid)
    board = [parsed[r][c] for r in range(9) for c in range(9)]
    masks = _init_masks(board)
    assert masks is not None
    row_mask, col_mask, box_mask = masks

    steps: list[SolveStep] = []
    # trail stores tuples of (cell_idx, is_branch_root)
    undo_trail: list[tuple[int, bool]] = []

    def record_place(idx: int, bit: int, step_type: StepType, reason: str) -> None:
        digit = bit.bit_length()
        board[idx] = digit
        row_mask[CELL_ROW[idx]] |= bit
        col_mask[CELL_COL[idx]] |= bit
        box_mask[CELL_BOX[idx]] |= bit
        undo_trail.append((idx, step_type == StepType.GUESS))
        steps.append(
            SolveStep(
                step_type=step_type,
                row=CELL_ROW[idx],
                col=CELL_COL[idx],
                value=digit,
                reason=reason,
                board_snapshot=tuple(board),
                candidates_snapshot=_snapshot_candidates(board, row_mask, col_mask, box_mask),
            )
        )

    def record_undo_to(mark: int) -> None:
        while len(undo_trail) > mark:
            idx, is_guess = undo_trail.pop()
            prev_digit = board[idx]
            bit = 1 << (prev_digit - 1)
            board[idx] = 0
            row_mask[CELL_ROW[idx]] ^= bit
            col_mask[CELL_COL[idx]] ^= bit
            box_mask[CELL_BOX[idx]] ^= bit
            kind = "분기 시도 취소" if is_guess else "연쇄 확정 되돌리기"
            steps.append(
                SolveStep(
                    step_type=StepType.BACKTRACK,
                    row=CELL_ROW[idx],
                    col=CELL_COL[idx],
                    value=0,
                    reason=f"백트래킹 ({kind}: 숫자 {prev_digit} 제거)",
                    board_snapshot=tuple(board),
                    candidates_snapshot=_snapshot_candidates(board, row_mask, col_mask, box_mask),
                )
            )

    def dfs_trace() -> bool:
        while True:
            changed = False
            min_cnt = 10
            best_idx = -1
            best_avail = 0

            for idx in range(81):
                if board[idx] == 0:
                    avail = (
                        ~(row_mask[CELL_ROW[idx]] | col_mask[CELL_COL[idx]] | box_mask[CELL_BOX[idx]])
                        & ALL_CANDIDATES_MASK
                    )
                    if avail == 0:
                        return False
                    cnt = avail.bit_count()
                    if cnt == 1:
                        record_place(
                            idx,
                            avail,
                            StepType.PROPAGATE,
                            "Naked Single (유일 후보 확정)",
                        )
                        changed = True
                    elif cnt < min_cnt:
                        min_cnt = cnt
                        best_idx = idx
                        best_avail = avail

            if changed:
                continue

            if best_idx == -1:
                return True

            for unit, unit_name in ALL_UNITS_WITH_NAMES:
                once = 0
                multi = 0
                for idx in unit:
                    if board[idx] == 0:
                        avail = (
                            ~(
                                row_mask[CELL_ROW[idx]]
                                | col_mask[CELL_COL[idx]]
                                | box_mask[CELL_BOX[idx]]
                            )
                            & ALL_CANDIDATES_MASK
                        )
                        multi |= once & avail
                        once |= avail

                singles = once & ~multi
                if singles:
                    for idx in unit:
                        if board[idx] == 0:
                            avail = (
                                ~(
                                    row_mask[CELL_ROW[idx]]
                                    | col_mask[CELL_COL[idx]]
                                    | box_mask[CELL_BOX[idx]]
                                )
                                & ALL_CANDIDATES_MASK
                            )
                            hit = avail & singles
                            if hit:
                                if hit.bit_count() > 1:
                                    return False
                                record_place(
                                    idx,
                                    hit,
                                    StepType.PROPAGATE,
                                    f"Hidden Single ({unit_name} 내 유일 위치)",
                                )
                                changed = True
                                singles ^= hit
                                if not singles:
                                    break

            if not changed:
                break

        avail = best_avail
        while avail:
            bit = avail & -avail
            avail ^= bit
            digit = bit.bit_length()
            branch_mark = len(undo_trail)
            record_place(
                best_idx,
                bit,
                StepType.GUESS,
                f"MRV 분기 탐색 (후보 {min_cnt}개 중 {digit} 시도)",
            )
            if dfs_trace():
                return True
            record_undo_to(branch_mark)

        return False

    dfs_trace()
    return fast_result, steps


def count_solutions(
    grid: str | Sequence[Sequence[int]] | Sequence[int],
    limit: int = 2,
) -> int:
    """Count number of valid solutions up to `limit` (default 2 for uniqueness checks)."""
    if limit <= 0:
        return 0
    parsed = parse_grid(grid)
    board = [parsed[r][c] for r in range(9) for c in range(9)]
    masks = _init_masks(board)
    if masks is None:
        return 0

    row_mask, col_mask, box_mask = masks
    undo_trail: list[int] = []
    solutions = 0

    def place(idx: int, bit: int) -> None:
        board[idx] = bit.bit_length()
        row_mask[CELL_ROW[idx]] |= bit
        col_mask[CELL_COL[idx]] |= bit
        box_mask[CELL_BOX[idx]] |= bit
        undo_trail.append(idx)

    def undo_to(mark: int) -> None:
        while len(undo_trail) > mark:
            idx = undo_trail.pop()
            bit = 1 << (board[idx] - 1)
            board[idx] = 0
            row_mask[CELL_ROW[idx]] ^= bit
            col_mask[CELL_COL[idx]] ^= bit
            box_mask[CELL_BOX[idx]] ^= bit

    def dfs() -> None:
        nonlocal solutions
        if solutions >= limit:
            return

        while True:
            changed = False
            min_cnt = 10
            best_idx = -1
            best_avail = 0

            for idx in range(81):
                if board[idx] == 0:
                    avail = (
                        ~(row_mask[CELL_ROW[idx]] | col_mask[CELL_COL[idx]] | box_mask[CELL_BOX[idx]])
                        & ALL_CANDIDATES_MASK
                    )
                    if avail == 0:
                        return
                    cnt = avail.bit_count()
                    if cnt == 1:
                        place(idx, avail)
                        changed = True
                    elif cnt < min_cnt:
                        min_cnt = cnt
                        best_idx = idx
                        best_avail = avail

            if changed:
                continue

            if best_idx == -1:
                solutions += 1
                return

            for unit in ALL_UNITS:
                once = 0
                multi = 0
                for idx in unit:
                    if board[idx] == 0:
                        avail = (
                            ~(
                                row_mask[CELL_ROW[idx]]
                                | col_mask[CELL_COL[idx]]
                                | box_mask[CELL_BOX[idx]]
                            )
                            & ALL_CANDIDATES_MASK
                        )
                        multi |= once & avail
                        once |= avail

                singles = once & ~multi
                if singles:
                    for idx in unit:
                        if board[idx] == 0:
                            avail = (
                                ~(
                                    row_mask[CELL_ROW[idx]]
                                    | col_mask[CELL_COL[idx]]
                                    | box_mask[CELL_BOX[idx]]
                                )
                                & ALL_CANDIDATES_MASK
                            )
                            hit = avail & singles
                            if hit:
                                if hit.bit_count() > 1:
                                    return
                                place(idx, hit)
                                changed = True
                                singles ^= hit
                                if not singles:
                                    break

            if not changed:
                break

        avail = best_avail
        while avail and solutions < limit:
            bit = avail & -avail
            avail ^= bit
            branch_mark = len(undo_trail)
            place(best_idx, bit)
            dfs()
            undo_to(branch_mark)

    dfs()
    return solutions
