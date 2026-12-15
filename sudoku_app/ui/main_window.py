"""Main PySide6 window integrating the Sudoku board, controls, and solver visualizer."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..generator import Difficulty, generate_puzzle
from ..solver import SolveStep, SolverResult, StepType, solve_with_steps
from .board_widget import SudokuBoardWidget
from .styles import APP_STYLESHEET


class MainWindow(QMainWindow):
    """Primary GUI window for Sudoku generation, editing, and fast solver visualization."""

    def __init__(self, initial_difficulty: Difficulty = Difficulty.HARD) -> None:
        super().__init__()
        self.setWindowTitle("스도쿠 초고속 풀이 시각화 (Bitmask + MRV Solver)")
        self.resize(1020, 740)
        self.setStyleSheet(APP_STYLESHEET)

        # Visualization playback state
        self._steps: list[SolveStep] = []
        self._step_index: int = 0
        self._last_result: SolverResult | None = None
        self._is_playing: bool = False
        self._vis_propagations: int = 0
        self._vis_guesses: int = 0
        self._vis_backtracks: int = 0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_timer_tick)

        self._build_ui()

        # Select initial difficulty and generate first puzzle
        idx = self.difficulty_combo.findData(initial_difficulty)
        if idx >= 0:
            self.difficulty_combo.setCurrentIndex(idx)
        self.generate_new_puzzle()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootContainer")
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(18)

        # ================= LEFT COLUMN: Board + Legend + Number Pad =================
        left_col = QVBoxLayout()
        left_col.setSpacing(12)

        header_box = QVBoxLayout()
        header_box.setSpacing(2)
        title_lbl = QLabel("스도쿠 초고속 풀이 시각화")
        title_lbl.setObjectName("AppTitle")
        subtitle_lbl = QLabel(
            "9-Bit Bitmask 제약 전파 (Naked / Hidden Singles) + MRV(최소 잔여 후보) 백트래킹 엔진"
        )
        subtitle_lbl.setObjectName("AppSubtitle")
        header_box.addWidget(title_lbl)
        header_box.addWidget(subtitle_lbl)
        left_col.addLayout(header_box)

        board_card = QFrame()
        board_card.setObjectName("Card")
        board_card_layout = QVBoxLayout(board_card)
        board_card_layout.setContentsMargins(12, 12, 12, 12)
        board_card_layout.setSpacing(8)

        self.board_widget = SudokuBoardWidget()
        self.board_widget.board_edited.connect(self._on_board_edited)
        board_card_layout.addWidget(self.board_widget, stretch=1)

        # Color Legend Bar
        legend_row = QHBoxLayout()
        legend_row.setSpacing(12)
        legend_items = [
            ("#0F172A", "#F8FAFC", "문제 힌트"),
            ("#2563EB", "#EFF6FF", "직접 입력"),
            ("#047857", "#D1FAE5", "논리 확정 (Single)"),
            ("#B45309", "#FEF3C7", "MRV 분기 탐색"),
            ("#DC2626", "#FEE2E2", "백트래킹 / 충돌"),
        ]
        legend_row.addStretch()
        for fg, bg, text in legend_items:
            badge = QLabel(f"● {text}")
            badge.setStyleSheet(
                f"background-color: {bg}; color: {fg}; border: 1px solid #CBD5E1; "
                "border-radius: 6px; padding: 3px 8px; font-size: 11px; font-weight: 700;"
            )
            legend_row.addWidget(badge)
        legend_row.addStretch()
        board_card_layout.addLayout(legend_row)

        # On-screen Number Pad (1..9 + Erase)
        numpad_row = QHBoxLayout()
        numpad_row.setSpacing(6)
        for digit in range(1, 10):
            btn = QPushButton(str(digit))
            btn.setObjectName("NumpadButton")
            btn.clicked.connect(lambda _checked=False, d=digit: self.board_widget.input_digit(d))
            numpad_row.addWidget(btn)
        erase_btn = QPushButton("지우기")
        erase_btn.setObjectName("NumpadButton")
        erase_btn.clicked.connect(lambda: self.board_widget.input_digit(0))
        numpad_row.addWidget(erase_btn)
        self._numpad_buttons = [
            numpad_row.itemAt(i).widget() for i in range(numpad_row.count())
        ]
        board_card_layout.addLayout(numpad_row)

        left_col.addWidget(board_card, stretch=1)
        main_layout.addLayout(left_col, stretch=3)

        # ================= RIGHT COLUMN: Control & Telemetry Cards =================
        right_col = QVBoxLayout()
        right_col.setSpacing(14)

        # --- Card 1: Puzzle Management ---
        puzzle_card = QFrame()
        puzzle_card.setObjectName("Card")
        p_layout = QVBoxLayout(puzzle_card)
        p_layout.setContentsMargins(16, 14, 16, 14)
        p_layout.setSpacing(10)

        p_title = QLabel("1. 스도쿠 보드 설정")
        p_title.setObjectName("SectionTitle")
        p_layout.addWidget(p_title)

        diff_row = QHBoxLayout()
        diff_lbl = QLabel("난이도:")
        diff_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        self.difficulty_combo = QComboBox()
        for diff in Difficulty:
            self.difficulty_combo.addItem(diff.value, userData=diff)
        diff_row.addWidget(diff_lbl)
        diff_row.addWidget(self.difficulty_combo, stretch=1)
        p_layout.addLayout(diff_row)

        self.new_puzzle_btn = QPushButton("새 퍼즐 생성")
        self.new_puzzle_btn.setObjectName("AccentButton")
        self.new_puzzle_btn.clicked.connect(self.generate_new_puzzle)
        p_layout.addWidget(self.new_puzzle_btn)

        sub_btn_row = QHBoxLayout()
        self.reset_btn = QPushButton("풀이 초기화")
        self.reset_btn.clicked.connect(self.reset_board_to_given)
        self.clear_btn = QPushButton("빈 보드 (직접 출제)")
        self.clear_btn.clicked.connect(self.clear_board_all)
        sub_btn_row.addWidget(self.reset_btn)
        sub_btn_row.addWidget(self.clear_btn)
        p_layout.addLayout(sub_btn_row)

        right_col.addWidget(puzzle_card)

        # --- Card 2: Visualization Controls ---
        vis_card = QFrame()
        vis_card.setObjectName("Card")
        v_layout = QVBoxLayout(vis_card)
        v_layout.setContentsMargins(16, 14, 16, 14)
        v_layout.setSpacing(10)

        v_title = QLabel("2. 풀이 과정 시각화 제어")
        v_title.setObjectName("SectionTitle")
        v_layout.addWidget(v_title)

        self.solve_btn = QPushButton("▶ 풀기 시작 (시각화)")
        self.solve_btn.setObjectName("PrimarySolveButton")
        self.solve_btn.clicked.connect(self.start_visualization)
        v_layout.addWidget(self.solve_btn)

        playback_row = QHBoxLayout()
        playback_row.setSpacing(6)
        self.pause_btn = QPushButton("일시정지")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.toggle_pause)

        self.step_btn = QPushButton("한 단계 ▶")
        self.step_btn.setEnabled(False)
        self.step_btn.clicked.connect(self.step_once)

        self.instant_btn = QPushButton("즉시 완료 ⏭")
        self.instant_btn.setEnabled(False)
        self.instant_btn.clicked.connect(self.finish_instantly)

        playback_row.addWidget(self.pause_btn)
        playback_row.addWidget(self.step_btn)
        playback_row.addWidget(self.instant_btn)
        v_layout.addLayout(playback_row)

        speed_header = QHBoxLayout()
        speed_title = QLabel("시각화 재생 속도")
        speed_title.setStyleSheet("font-size: 12px; font-weight: 600; color: #334155;")
        self.speed_value_lbl = QLabel("")
        self.speed_value_lbl.setStyleSheet("font-size: 12px; font-weight: 700; color: #2563EB;")
        speed_header.addWidget(speed_title)
        speed_header.addStretch()
        speed_header.addWidget(self.speed_value_lbl)
        v_layout.addLayout(speed_header)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(1, 100)
        self.speed_slider.setValue(58)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        v_layout.addWidget(self.speed_slider)

        self.candidates_cb = QCheckBox("빈칸 후보 숫자 (Pencil Marks) 실시간 표시")
        self.candidates_cb.setChecked(True)
        self.candidates_cb.toggled.connect(self.board_widget.set_show_candidates)
        v_layout.addWidget(self.candidates_cb)

        right_col.addWidget(vis_card)

        # --- Card 3: Solver Performance & Telemetry ---
        stats_card = QFrame()
        stats_card.setObjectName("Card")
        s_layout = QVBoxLayout(stats_card)
        s_layout.setContentsMargins(16, 14, 16, 14)
        s_layout.setSpacing(10)

        s_title = QLabel("3. 알고리즘 속도 및 탐색 통계")
        s_title.setObjectName("SectionTitle")
        s_layout.addWidget(s_title)

        metrics_grid = QGridLayout()
        metrics_grid.setHorizontalSpacing(12)
        metrics_grid.setVerticalSpacing(8)

        self.time_val_lbl = self._add_metric(
            metrics_grid, 0, 0, "순수 알고리즘 시간", "- ms", "MetricValueAccent"
        )
        self.clues_val_lbl = self._add_metric(
            metrics_grid, 0, 1, "현재 채워진 칸", "0 / 81", "MetricValue"
        )
        self.prop_val_lbl = self._add_metric(
            metrics_grid, 1, 0, "논리 확정 (Singles)", "0", "MetricValueGreen"
        )
        self.guess_val_lbl = self._add_metric(
            metrics_grid, 1, 1, "MRV 분기 시도", "0", "MetricValueAmber"
        )
        self.backtrack_val_lbl = self._add_metric(
            metrics_grid, 2, 0, "백트래킹 횟수", "0", "MetricValueRed"
        )
        self.step_count_lbl = self._add_metric(
            metrics_grid, 2, 1, "시각화 진행 단계", "0 / 0", "MetricValue"
        )
        s_layout.addLayout(metrics_grid)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        s_layout.addWidget(self.progress_bar)

        self.step_banner = QLabel("새 퍼즐이 준비되었습니다. [풀기 시작] 버튼을 눌러보세요.")
        self.step_banner.setObjectName("StepBanner")
        self.step_banner.setWordWrap(True)
        self.step_banner.setMinimumHeight(54)
        s_layout.addWidget(self.step_banner)

        right_col.addWidget(stats_card)
        right_col.addStretch()

        main_layout.addLayout(right_col, stretch=2)
        self._on_speed_changed(self.speed_slider.value())

    def _add_metric(
        self,
        grid: QGridLayout,
        row: int,
        col: int,
        title: str,
        initial: str,
        value_object_name: str,
    ) -> QLabel:
        box = QVBoxLayout()
        box.setSpacing(1)
        t_lbl = QLabel(title)
        t_lbl.setObjectName("MetricTitle")
        v_lbl = QLabel(initial)
        v_lbl.setObjectName(value_object_name)
        box.addWidget(t_lbl)
        box.addWidget(v_lbl)
        grid.addLayout(box, row, col)
        return v_lbl

    def _compute_playback_params(self) -> tuple[int, int]:
        """Return (timer_interval_ms, steps_per_tick) from speed slider (1..100)."""
        val = self.speed_slider.value()
        if val <= 75:
            # Smoothly map 1..75 -> 260ms .. 14ms, 1 step per tick
            ratio = (val - 1) / 74.0
            interval_ms = int(round(260 * ((1.0 - ratio) ** 1.8) + 14))
            return max(12, interval_ms), 1
        # Turbo zone 76..100 -> 12ms interval, 2..26 steps per frame
        steps_per_tick = 2 + (val - 76)
        return 12, steps_per_tick

    def _on_speed_changed(self, _value: int) -> None:
        interval_ms, batch = self._compute_playback_params()
        if batch == 1:
            self.speed_value_lbl.setText(f"{interval_ms} ms / 단계")
        else:
            self.speed_value_lbl.setText(f"초고속 (프레임당 {batch}단계)")
        if self._timer.isActive():
            self._timer.setInterval(interval_ms)

    def _stop_playback(self, unlock_board: bool = True) -> None:
        self._timer.stop()
        self._is_playing = False
        self.board_widget.interactive_enabled = unlock_board
        for w in self._numpad_buttons:
            if w is not None:
                w.setEnabled(unlock_board)
        self.solve_btn.setEnabled(True)

    def _reset_stats_display(self) -> None:
        self._steps = []
        self._step_index = 0
        self._last_result = None
        self._vis_propagations = 0
        self._vis_guesses = 0
        self._vis_backtracks = 0

        self.time_val_lbl.setText("- ms")
        self.clues_val_lbl.setText(f"{self.board_widget.board.clue_count()} / 81")
        self.prop_val_lbl.setText("0")
        self.guess_val_lbl.setText("0")
        self.backtrack_val_lbl.setText("0")
        self.step_count_lbl.setText("0 / 0")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("일시정지")
        self.step_btn.setEnabled(False)
        self.instant_btn.setEnabled(False)

    def _on_board_edited(self) -> None:
        conflicts = self.board_widget.board.find_conflicts()
        clues = self.board_widget.board.clue_count()
        self.clues_val_lbl.setText(f"{clues} / 81")
        if conflicts:
            self.step_banner.setText(
                f"경고: 현재 보드에 중복 숫자 충돌({len(conflicts)}칸)이 있습니다. 수정 후 풀어주세요."
            )
        elif self.board_widget.board.is_complete():
            self.step_banner.setText("축하합니다! 스도쿠 보드가 올바르게 완성되었습니다.")
        else:
            self.step_banner.setText(
                f"보드 편집 중 (채워진 칸: {clues}/81). [풀기 시작]을 누르면 시각화가 시작됩니다."
            )

    def generate_new_puzzle(self) -> None:
        """Stop any running playback and generate a fresh unique-solution puzzle."""
        self._stop_playback(unlock_board=True)
        diff: Difficulty = self.difficulty_combo.currentData()
        puzzle = generate_puzzle(diff)
        self.board_widget.set_board_puzzle(puzzle, mark_as_given=True)
        self._reset_stats_display()
        self.step_banner.setText(
            f"[{diff.value}] 퍼즐이 생성되었습니다 (초기 힌트 {self.board_widget.board.clue_count()}개)."
        )

    def reset_board_to_given(self) -> None:
        """Reset solver/user inputs back to the locked puzzle clues."""
        self._stop_playback(unlock_board=True)
        self.board_widget.board.reset_to_given()
        self.board_widget.clear_visualization_state()
        self._reset_stats_display()
        self.step_banner.setText("초기 문제 상태로 되돌렸습니다.")

    def clear_board_all(self) -> None:
        """Clear all 81 cells so the user can enter any custom puzzle."""
        self._stop_playback(unlock_board=True)
        self.board_widget.board.clear_all()
        self.board_widget.clear_visualization_state()
        self._reset_stats_display()
        self.step_banner.setText(
            "빈 보드입니다. 마우스/키보드(1~9)로 원하는 문제를 입력한 뒤 [풀기 시작]을 눌러보세요."
        )

    def start_visualization(self) -> None:
        """Solve the current board with Bitmask+MRV and launch step-by-step playback."""
        self._stop_playback(unlock_board=True)

        # If solver already filled cells previously, reset back to given clues first.
        # If no cells are marked given yet (custom board mode), lock current clues as given!
        has_any_given = any(
            self.board_widget.board.given[r][c] for r in range(9) for c in range(9)
        )
        if not has_any_given and self.board_widget.board.clue_count() > 0:
            if not self.board_widget.board.is_valid():
                self.step_banner.setText(
                    "초기 입력 숫자에 중복 충돌이 있어 풀이를 시작할 수 없습니다."
                )
                return
            self.board_widget.board.lock_nonzero_as_given()
        elif self.board_widget.board.is_complete():
            self.board_widget.board.reset_to_given()

        self.board_widget.clear_visualization_state()

        if not self.board_widget.board.is_valid():
            self.step_banner.setText(
                "보드에 규칙 위반(중복 숫자)이 존재합니다. 잘못 입력한 숫자를 지우거나 초기화하세요."
            )
            return

        result, steps = solve_with_steps(self.board_widget.board.grid)
        self._last_result = result
        self.time_val_lbl.setText(f"{result.elapsed_ms:.3f} ms")

        if not result.solved:
            self.step_banner.setText(f"풀이 실패: {result.message}")
            return

        self._steps = steps
        self._step_index = 0
        self._vis_propagations = 0
        self._vis_guesses = 0
        self._vis_backtracks = 0

        total = len(steps)
        if total == 0:
            self.step_banner.setText("이미 완성된 스도쿠 보드입니다.")
            return

        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(0)
        self.step_count_lbl.setText(f"0 / {total}")

        # Lock manual editing during visualization playback
        self.board_widget.interactive_enabled = False
        for w in self._numpad_buttons:
            if w is not None:
                w.setEnabled(False)

        self.solve_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.pause_btn.setText("일시정지")
        self.step_btn.setEnabled(False)
        self.instant_btn.setEnabled(True)

        self._is_playing = True
        interval_ms, _ = self._compute_playback_params()
        self._timer.start(interval_ms)

    def toggle_pause(self) -> None:
        """Pause or resume active visualization playback."""
        if not self._steps or self._step_index >= len(self._steps):
            return
        if self._is_playing:
            self._timer.stop()
            self._is_playing = False
            self.pause_btn.setText("▶ 재개")
            self.step_btn.setEnabled(True)
        else:
            self._is_playing = True
            self.pause_btn.setText("일시정지")
            self.step_btn.setEnabled(False)
            interval_ms, _ = self._compute_playback_params()
            self._timer.start(interval_ms)

    def step_once(self) -> None:
        """Advance visualization by exactly one atomic `SolveStep`."""
        if self._step_index < len(self._steps):
            self._apply_single_step(self._steps[self._step_index])
            self._step_index += 1
            self._update_step_telemetry(self._steps[self._step_index - 1])
            if self._step_index >= len(self._steps):
                self._finalize_visualization()

    def finish_instantly(self) -> None:
        """Fast-forward through all remaining visualization steps immediately."""
        if not self._steps:
            return
        self._timer.stop()
        while self._step_index < len(self._steps):
            step = self._steps[self._step_index]
            self.board_widget.apply_solve_step(step)
            self._tally_step(step)
            self._step_index += 1
        self._update_step_telemetry(self._steps[-1])
        self._finalize_visualization()

    def _on_timer_tick(self) -> None:
        if self._step_index >= len(self._steps):
            self._finalize_visualization()
            return

        _, batch = self._compute_playback_params()
        last_step: SolveStep | None = None
        for _ in range(batch):
            if self._step_index >= len(self._steps):
                break
            last_step = self._steps[self._step_index]
            self._apply_single_step(last_step)
            self._step_index += 1

        if last_step is not None:
            self._update_step_telemetry(last_step)

        if self._step_index >= len(self._steps):
            self._finalize_visualization()

    def _tally_step(self, step: SolveStep) -> None:
        if step.step_type == StepType.PROPAGATE:
            self._vis_propagations += 1
        elif step.step_type == StepType.GUESS:
            self._vis_guesses += 1
        elif step.step_type == StepType.BACKTRACK:
            self._vis_backtracks += 1

    def _apply_single_step(self, step: SolveStep) -> None:
        self.board_widget.apply_solve_step(step)
        self._tally_step(step)

    def _update_step_telemetry(self, step: SolveStep) -> None:
        total = len(self._steps)
        self.progress_bar.setValue(self._step_index)
        self.step_count_lbl.setText(f"{self._step_index} / {total}")
        self.clues_val_lbl.setText(f"{self.board_widget.board.clue_count()} / 81")
        self.prop_val_lbl.setText(str(self._vis_propagations))
        self.guess_val_lbl.setText(str(self._vis_guesses))
        self.backtrack_val_lbl.setText(str(self._vis_backtracks))

        coord = f"({step.row + 1}행, {step.col + 1}열)"
        if step.step_type == StepType.PROPAGATE:
            tag = "[논리 확정]"
            detail = f"{coord} = {step.value} — {step.reason}"
        elif step.step_type == StepType.GUESS:
            tag = "[MRV 분기]"
            detail = f"{coord} = {step.value} — {step.reason}"
        else:
            tag = "[백트래킹]"
            detail = f"{coord} — {step.reason}"
        self.step_banner.setText(f"{tag} {detail}")

    def _finalize_visualization(self) -> None:
        self._stop_playback(unlock_board=True)
        self.board_widget.active_step_cell = None
        self.board_widget.active_step_type = None
        self.board_widget.update()

        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("일시정지")
        self.step_btn.setEnabled(False)
        self.instant_btn.setEnabled(False)

        if self._last_result is not None:
            self.step_banner.setText(
                f"풀이 완료! 순수 알고리즘 연산 시간: {self._last_result.elapsed_ms:.3f} ms "
                f"(총 {len(self._steps)} 시각화 스텝 완료)"
            )
