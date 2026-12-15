"""9x9 Sudoku board model with conflict detection and candidate bitmask support."""

from __future__ import annotations

from typing import Iterable, Sequence

ALL_CANDIDATES_MASK = 0x1FF  # 9 bits: bit (d - 1) represents digit d in 1..9


def mask_to_digits(mask: int) -> list[int]:
    """Convert a 9-bit candidate bitmask into a sorted list of digits (1..9)."""
    digits: list[int] = []
    m = mask & ALL_CANDIDATES_MASK
    while m:
        lsb = m & -m
        digits.append(lsb.bit_length())
        m ^= lsb
    return digits


def parse_grid(source: str | Sequence[Sequence[int]] | Sequence[int]) -> list[list[int]]:
    """Normalize a string, flat 81-sequence, or 9x9 matrix into a 9x9 int grid."""
    if isinstance(source, str):
        cleaned = [
            0 if ch in ".0" else int(ch)
            for ch in source
            if ch in ".0123456789"
        ]
        if len(cleaned) != 81:
            raise ValueError(f"Expected 81 Sudoku cells in string, got {len(cleaned)}")
        return [cleaned[r * 9 : (r + 1) * 9] for r in range(9)]

    if len(source) == 81 and not isinstance(source[0], (list, tuple)):
        flat = [int(v) for v in source]  # type: ignore[arg-type]
        if any(v < 0 or v > 9 for v in flat):
            raise ValueError("Cell values must be between 0 and 9")
        return [flat[r * 9 : (r + 1) * 9] for r in range(9)]

    if len(source) != 9:
        raise ValueError("Grid must have 9 rows or 81 flat elements")

    grid: list[list[int]] = []
    for row in source:
        if not isinstance(row, Iterable):
            raise ValueError("Each row must be an iterable of 9 integers")
        vals = [int(v) for v in row]
        if len(vals) != 9 or any(v < 0 or v > 9 for v in vals):
            raise ValueError("Each row must contain 9 integers between 0 and 9")
        grid.append(vals)
    return grid


class SudokuBoard:
    """Mutable 9x9 Sudoku board tracking given clues, user/solver values, and conflicts."""

    def __init__(
        self,
        initial_grid: str | Sequence[Sequence[int]] | Sequence[int] | None = None,
        mark_as_given: bool = True,
    ) -> None:
        self.grid: list[list[int]] = [[0] * 9 for _ in range(9)]
        self.given: list[list[bool]] = [[False] * 9 for _ in range(9)]
        if initial_grid is not None:
            self.load_puzzle(initial_grid, mark_as_given=mark_as_given)

    def load_puzzle(
        self,
        puzzle: str | Sequence[Sequence[int]] | Sequence[int],
        mark_as_given: bool = True,
    ) -> None:
        """Load a puzzle into the board and optionally lock non-zero cells as given."""
        parsed = parse_grid(puzzle)
        self.grid = [row[:] for row in parsed]
        if mark_as_given:
            self.given = [[val != 0 for val in row] for row in parsed]
        else:
            self.given = [[False] * 9 for _ in range(9)]

    def clear_all(self) -> None:
        """Clear every cell including given locks (for manual puzzle creation)."""
        self.grid = [[0] * 9 for _ in range(9)]
        self.given = [[False] * 9 for _ in range(9)]

    def reset_to_given(self) -> None:
        """Erase all non-given cells back to 0."""
        for r in range(9):
            for c in range(9):
                if not self.given[r][c]:
                    self.grid[r][c] = 0

    def lock_nonzero_as_given(self) -> None:
        """Lock all currently filled cells as given puzzle clues."""
        for r in range(9):
            for c in range(9):
                self.given[r][c] = self.grid[r][c] != 0

    def set_value(self, row: int, col: int, value: int, force: bool = False) -> bool:
        """Set a cell value (0..9). Returns False if cell is locked and force=False."""
        if not (0 <= row < 9 and 0 <= col < 9):
            raise IndexError(f"Cell ({row}, {col}) out of 9x9 bounds")
        if not (0 <= value <= 9):
            raise ValueError(f"Invalid Sudoku digit: {value}")
        if self.given[row][col] and not force:
            return False
        self.grid[row][col] = value
        return True

    def apply_flat_snapshot(self, flat_grid: Sequence[int]) -> None:
        """Apply an 81-element flat board snapshot directly into non-given/all cells."""
        if len(flat_grid) != 81:
            raise ValueError("Snapshot must have 81 cells")
        for idx, val in enumerate(flat_grid):
            self.grid[idx // 9][idx % 9] = val

    def to_flat(self) -> tuple[int, ...]:
        """Return an 81-element flat tuple representation of the grid."""
        return tuple(self.grid[r][c] for r in range(9) for c in range(9))

    def copy_grid(self) -> list[list[int]]:
        """Return a deep copy of the 9x9 integer grid."""
        return [row[:] for row in self.grid]

    def clue_count(self) -> int:
        """Return number of currently non-zero cells."""
        return sum(1 for r in range(9) for c in range(9) if self.grid[r][c] != 0)

    def find_conflicts(self) -> set[tuple[int, int]]:
        """Return coordinates of all cells violating row, column, or 3x3 box uniqueness."""
        conflicts: set[tuple[int, int]] = set()

        # Row conflicts
        for r in range(9):
            seen: dict[int, int] = {}
            for c in range(9):
                val = self.grid[r][c]
                if val == 0:
                    continue
                if val in seen:
                    conflicts.add((r, c))
                    conflicts.add((r, seen[val]))
                else:
                    seen[val] = c

        # Column conflicts
        for c in range(9):
            seen = {}
            for r in range(9):
                val = self.grid[r][c]
                if val == 0:
                    continue
                if val in seen:
                    conflicts.add((r, c))
                    conflicts.add((seen[val], c))
                else:
                    seen[val] = r

        # 3x3 Box conflicts
        for br in range(3):
            for bc in range(3):
                seen_box: dict[int, tuple[int, int]] = {}
                for dr in range(3):
                    for dc in range(3):
                        r, c = br * 3 + dr, bc * 3 + dc
                        val = self.grid[r][c]
                        if val == 0:
                            continue
                        if val in seen_box:
                            conflicts.add((r, c))
                            conflicts.add(seen_box[val])
                        else:
                            seen_box[val] = (r, c)

        return conflicts

    def is_valid(self) -> bool:
        """Return True if no duplicate non-zero numbers exist in any row, col, or box."""
        return len(self.find_conflicts()) == 0

    def is_complete(self) -> bool:
        """Return True if every cell is filled (1..9) and valid."""
        return all(self.grid[r][c] != 0 for r in range(9) for c in range(9)) and self.is_valid()

    def get_candidates_masks(self) -> tuple[int, ...]:
        """Compute 9-bit candidate bitmasks for all 81 cells (0 for already filled cells)."""
        row_mask = [0] * 9
        col_mask = [0] * 9
        box_mask = [0] * 9

        for r in range(9):
            for c in range(9):
                val = self.grid[r][c]
                if val != 0:
                    bit = 1 << (val - 1)
                    row_mask[r] |= bit
                    col_mask[c] |= bit
                    box_mask[(r // 3) * 3 + (c // 3)] |= bit

        masks = [0] * 81
        for r in range(9):
            rm = row_mask[r]
            br = (r // 3) * 3
            for c in range(9):
                if self.grid[r][c] == 0:
                    used = rm | col_mask[c] | box_mask[br + (c // 3)]
                    masks[r * 9 + c] = (~used) & ALL_CANDIDATES_MASK
        return tuple(masks)
