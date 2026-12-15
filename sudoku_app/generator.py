"""Difficulty-based Sudoku puzzle generator guaranteeing a unique solution."""

from __future__ import annotations

from enum import Enum
import random

from .board import ALL_CANDIDATES_MASK, mask_to_digits, parse_grid
from .solver import CELL_BOX, CELL_COL, CELL_ROW, count_solutions

# Arto Inkala's famous "World's Hardest Sudoku" (2012) - ideal benchmark for MRV + backtracking
ARTO_INKALA_HARDEST = (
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


class Difficulty(Enum):
    """Supported puzzle difficulty presets."""

    EASY = "쉬움 (Easy)"
    MEDIUM = "보통 (Medium)"
    HARD = "어려움 (Hard)"
    EXPERT = "전문가 (Expert)"
    EXTREME_PRESET = "극한 예제 (Arto Inkala)"


DIFFICULTY_CLUE_RANGES: dict[Difficulty, tuple[int, int]] = {
    Difficulty.EASY: (38, 42),
    Difficulty.MEDIUM: (31, 35),
    Difficulty.HARD: (26, 29),
    Difficulty.EXPERT: (22, 25),
}


def generate_full_board(rng: random.Random | None = None) -> list[list[int]]:
    """Generate a random valid complete 9x9 Sudoku solution grid using bitmask MRV search."""
    rand = rng if rng is not None else random.Random()
    board = [0] * 81
    row_mask = [0] * 9
    col_mask = [0] * 9
    box_mask = [0] * 9

    # Seed the 3 independent diagonal 3x3 boxes (0, 4, 8) immediately in O(1)
    digits = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    for diag_box in (0, 1, 2):
        perm = digits[:]
        rand.shuffle(perm)
        k = 0
        base_r = diag_box * 3
        base_c = diag_box * 3
        box_idx = diag_box * 4  # 0, 4, 8
        for dr in range(3):
            for dc in range(3):
                r = base_r + dr
                c = base_c + dc
                val = perm[k]
                k += 1
                bit = 1 << (val - 1)
                board[r * 9 + c] = val
                row_mask[r] |= bit
                col_mask[c] |= bit
                box_mask[box_idx] |= bit

    def fill() -> bool:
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
                if cnt < min_cnt:
                    min_cnt = cnt
                    best_idx = idx
                    best_avail = avail
                    if cnt == 1:
                        break

        if best_idx == -1:
            return True

        candidates = mask_to_digits(best_avail)
        rand.shuffle(candidates)
        r = CELL_ROW[best_idx]
        c = CELL_COL[best_idx]
        b = CELL_BOX[best_idx]

        for val in candidates:
            bit = 1 << (val - 1)
            board[best_idx] = val
            row_mask[r] |= bit
            col_mask[c] |= bit
            box_mask[b] |= bit
            if fill():
                return True
            board[best_idx] = 0
            row_mask[r] ^= bit
            col_mask[c] ^= bit
            box_mask[b] ^= bit

        return False

    fill()
    return [board[r * 9 : (r + 1) * 9] for r in range(9)]


def generate_puzzle(
    difficulty: Difficulty = Difficulty.MEDIUM,
    seed: int | None = None,
) -> list[list[int]]:
    """Generate a 9x9 Sudoku puzzle with a guaranteed unique solution for `difficulty`."""
    if difficulty == Difficulty.EXTREME_PRESET:
        return parse_grid(ARTO_INKALA_HARDEST)

    rand = random.Random(seed)
    solution = generate_full_board(rand)
    flat = [solution[r][c] for r in range(9) for c in range(9)]

    min_clues, max_clues = DIFFICULTY_CLUE_RANGES[difficulty]
    target_clues = rand.randint(min_clues, max_clues)
    clues_remaining = 81

    # Phase 1: Dig 180-degree rotational symmetric pairs for balanced visual layout
    symmetric_pairs: list[tuple[int, int]] = [(i, 80 - i) for i in range(41)]
    rand.shuffle(symmetric_pairs)

    for i, j in symmetric_pairs:
        if clues_remaining <= target_clues:
            break
        remove_count = 1 if i == j else 2
        if clues_remaining - remove_count < min_clues:
            continue

        saved_i, saved_j = flat[i], flat[j]
        flat[i] = 0
        flat[j] = 0

        if count_solutions(flat, limit=2) == 1:
            clues_remaining -= remove_count
        else:
            flat[i] = saved_i
            flat[j] = saved_j

    # Phase 2: Single-cell refinement if symmetric digging stopped above target_clues
    if clues_remaining > target_clues:
        filled_indices = [idx for idx in range(81) if flat[idx] != 0]
        rand.shuffle(filled_indices)
        for idx in filled_indices:
            if clues_remaining <= target_clues:
                break
            saved = flat[idx]
            flat[idx] = 0
            if count_solutions(flat, limit=2) == 1:
                clues_remaining -= 1
            else:
                flat[idx] = saved

    return [flat[r * 9 : (r + 1) * 9] for r in range(9)]
