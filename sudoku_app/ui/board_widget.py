"""Custom QPainter-based 9x9 Sudoku board widget with real-time solver visualization."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QKeyEvent, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..board import SudokuBoard
from ..solver import SolveStep, StepType
from . import styles


class SudokuBoardWidget(QWidget):
    """Interactive and animated 9x9 Sudoku board rendered with anti-aliased QPainter."""

    board_edited = Signal()

    def __init__(self, board: SudokuBoard | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.board: SudokuBoard = board if board is not None else SudokuBoard()
        self.selected: tuple[int, int] | None = (0, 0)
        self.show_candidates: bool = True
        self.interactive_enabled: bool = True

        # Per-cell visualization origin (PROPAGATE or GUESS) for non-given filled cells
        self.cell_states: list[list[StepType | None]] = [[None] * 9 for _ in range(9)]
        self.active_step_cell: tuple[int, int] | None = None
        self.active_step_type: StepType | None = None
        self.candidates_override: tuple[int, ...] | None = None

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(500, 500)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_board_puzzle(self, grid: list[list[int]], mark_as_given: bool = True) -> None:
        """Load a new puzzle and clear visualization overlays."""
        self.board.load_puzzle(grid, mark_as_given=mark_as_given)
        self.clear_visualization_state()
        self.update()

    def clear_visualization_state(self) -> None:
        """Reset step colors, active cursor highlight, and candidate overrides."""
        self.cell_states = [[None] * 9 for _ in range(9)]
        self.active_step_cell = None
        self.active_step_type = None
        self.candidates_override = None
        self.update()

    def apply_solve_step(self, step: SolveStep) -> None:
        """Apply a single `SolveStep` snapshot and update cell highlight state."""
        self.board.apply_flat_snapshot(step.board_snapshot)
        self.candidates_override = step.candidates_snapshot
        r, c = step.row, step.col
        self.active_step_cell = (r, c)
        self.active_step_type = step.step_type

        if step.step_type == StepType.PROPAGATE:
            self.cell_states[r][c] = StepType.PROPAGATE
        elif step.step_type == StepType.GUESS:
            self.cell_states[r][c] = StepType.GUESS
        elif step.step_type == StepType.BACKTRACK:
            self.cell_states[r][c] = None

        self.update()

    def set_show_candidates(self, enabled: bool) -> None:
        """Toggle display of 1..9 candidate pencil marks inside empty cells."""
        self.show_candidates = enabled
        self.update()

    def input_digit(self, value: int) -> None:
        """Enter digit 0..9 into the currently selected cell if editing is allowed."""
        if not self.interactive_enabled or self.selected is None:
            return
        r, c = self.selected
        if self.board.set_value(r, c, value):
            self.cell_states[r][c] = None
            self.candidates_override = None
            self.active_step_cell = None
            self.active_step_type = None
            self.update()
            self.board_edited.emit()

    def _board_geometry(self) -> tuple[float, float, float, float]:
        """Return (origin_x, origin_y, board_size, cell_size) centered in widget."""
        margin = 12.0
        avail_w = max(100.0, self.width() - 2 * margin)
        avail_h = max(100.0, self.height() - 2 * margin)
        side = min(avail_w, avail_h)
        cell = side / 9.0
        ox = (self.width() - side) / 2.0
        oy = (self.height() - side) / 2.0
        return ox, oy, side, cell

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        ox, oy, side, cell = self._board_geometry()
        conflicts = self.board.find_conflicts()
        candidates = (
            self.candidates_override
            if self.candidates_override is not None
            else (self.board.get_candidates_masks() if self.show_candidates else None)
        )

        sel_r, sel_c = self.selected if self.selected is not None else (-1, -1)
        sel_val = self.board.grid[sel_r][sel_c] if 0 <= sel_r < 9 and 0 <= sel_c < 9 else 0
        sel_box = (sel_r // 3, sel_c // 3) if sel_r >= 0 else (-1, -1)

        # Fonts scaled smoothly to cell size
        digit_font = QFont("Segoe UI", max(10, int(cell * 0.42)))
        digit_font.setWeight(QFont.Weight.Bold)

        user_font = QFont("Segoe UI", max(10, int(cell * 0.40)))
        user_font.setWeight(QFont.Weight.DemiBold)

        cand_font = QFont("Segoe UI", max(6, int(cell * 0.16)))
        cand_font.setWeight(QFont.Weight.Medium)

        # 1. Draw cell backgrounds
        for r in range(9):
            for c in range(9):
                rect = QRectF(ox + c * cell, oy + r * cell, cell, cell)
                is_alt_box = ((r // 3) + (c // 3)) % 2 == 1
                bg = styles.COLOR_ALT_BOX_BG if is_alt_box else styles.COLOR_BOARD_BG

                val = self.board.grid[r][c]
                state = self.cell_states[r][c]

                # Interactive selection & peer shading (when not overridden by solver state)
                if self.interactive_enabled and sel_r >= 0:
                    if r == sel_r or c == sel_c or (r // 3, c // 3) == sel_box:
                        bg = styles.COLOR_PEER_BG
                    if sel_val != 0 and val == sel_val:
                        bg = styles.COLOR_SAME_DIGIT_BG
                    if (r, c) == (sel_r, sel_c):
                        bg = styles.COLOR_SELECTED_BG

                # Solver step state tint
                if state == StepType.PROPAGATE:
                    bg = styles.COLOR_PROPAGATE_BG
                elif state == StepType.GUESS:
                    bg = styles.COLOR_GUESS_BG

                if self.active_step_cell == (r, c) and self.active_step_type == StepType.BACKTRACK:
                    bg = styles.COLOR_BACKTRACK_BG

                if (r, c) in conflicts:
                    bg = styles.COLOR_CONFLICT_BG

                painter.fillRect(rect, bg)

        # 2. Draw cell digits or candidate pencil marks
        for r in range(9):
            for c in range(9):
                rect = QRectF(ox + c * cell, oy + r * cell, cell, cell)
                val = self.board.grid[r][c]
                if val != 0:
                    if (r, c) in conflicts:
                        painter.setPen(styles.COLOR_CONFLICT_TEXT)
                        painter.setFont(digit_font)
                    elif self.board.given[r][c]:
                        painter.setPen(styles.COLOR_GIVEN_TEXT)
                        painter.setFont(digit_font)
                    elif self.cell_states[r][c] == StepType.PROPAGATE:
                        painter.setPen(styles.COLOR_PROPAGATE_TEXT)
                        painter.setFont(user_font)
                    elif self.cell_states[r][c] == StepType.GUESS:
                        painter.setPen(styles.COLOR_GUESS_TEXT)
                        painter.setFont(user_font)
                    else:
                        painter.setPen(styles.COLOR_USER_TEXT)
                        painter.setFont(user_font)

                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(val))
                elif self.show_candidates and candidates is not None:
                    mask = candidates[r * 9 + c]
                    if mask:
                        painter.setPen(styles.COLOR_CANDIDATE_TEXT)
                        painter.setFont(cand_font)
                        sub = cell / 3.0
                        for d in range(1, 10):
                            if mask & (1 << (d - 1)):
                                dr = (d - 1) // 3
                                dc = (d - 1) % 3
                                sub_rect = QRectF(
                                    ox + c * cell + dc * sub,
                                    oy + r * cell + dr * sub,
                                    sub,
                                    sub,
                                )
                                painter.drawText(sub_rect, Qt.AlignmentFlag.AlignCenter, str(d))

        # 3. Draw thin inner grid lines
        thin_pen = QPen(styles.COLOR_GRID_THIN, 1.0)
        painter.setPen(thin_pen)
        for i in range(1, 9):
            if i % 3 != 0:
                x = ox + i * cell
                y = oy + i * cell
                painter.drawLine(QPointF(x, oy), QPointF(x, oy + side))
                painter.drawLine(QPointF(ox, y), QPointF(ox + side, y))

        # 4. Draw thick 3x3 subgrid lines & outer frame
        thick_pen = QPen(styles.COLOR_GRID_THICK, 2.4)
        painter.setPen(thick_pen)
        for i in (3, 6):
            x = ox + i * cell
            y = oy + i * cell
            painter.drawLine(QPointF(x, oy), QPointF(x, oy + side))
            painter.drawLine(QPointF(ox, y), QPointF(ox + side, y))

        outer_pen = QPen(styles.COLOR_BOARD_OUTER, 3.0)
        painter.setPen(outer_pen)
        painter.drawRect(QRectF(ox, oy, side, side))

        # 5. Draw active selection border or active solver cursor highlight ring
        if self.active_step_cell is not None and self.active_step_type is not None:
            ar, ac = self.active_step_cell
            if self.active_step_type == StepType.PROPAGATE:
                ring_color = styles.COLOR_PROPAGATE_RING
            elif self.active_step_type == StepType.GUESS:
                ring_color = styles.COLOR_GUESS_RING
            else:
                ring_color = styles.COLOR_BACKTRACK_RING
            ring_pen = QPen(ring_color, 3.2)
            painter.setPen(ring_pen)
            painter.drawRect(QRectF(ox + ac * cell + 1.6, oy + ar * cell + 1.6, cell - 3.2, cell - 3.2))
        elif self.interactive_enabled and sel_r >= 0:
            sel_pen = QPen(styles.COLOR_SELECTED_BORDER, 2.5)
            painter.setPen(sel_pen)
            painter.drawRect(
                QRectF(ox + sel_c * cell + 1.3, oy + sel_r * cell + 1.3, cell - 2.6, cell - 2.6)
            )

        painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            ox, oy, side, cell = self._board_geometry()
            pos = event.position()
            if ox <= pos.x() < ox + side and oy <= pos.y() < oy + side:
                col = min(8, max(0, int((pos.x() - ox) // cell)))
                row = min(8, max(0, int((pos.y() - oy) // cell)))
                self.selected = (row, col)
                self.setFocus()
                self.update()
        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        r, c = self.selected if self.selected is not None else (0, 0)

        if key in (Qt.Key.Key_Up, Qt.Key.Key_W):
            self.selected = ((r - 1) % 9, c)
            self.update()
            return
        if key in (Qt.Key.Key_Down, Qt.Key.Key_S):
            self.selected = ((r + 1) % 9, c)
            self.update()
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_A):
            self.selected = (r, (c - 1) % 9)
            self.update()
            return
        if key in (Qt.Key.Key_Right, Qt.Key.Key_D):
            self.selected = (r, (c + 1) % 9)
            self.update()
            return

        if Qt.Key.Key_1 <= key <= Qt.Key.Key_9:
            self.input_digit(key - Qt.Key.Key_0)
            return
        if key in (Qt.Key.Key_0, Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            self.input_digit(0)
            return

        super().keyPressEvent(event)
