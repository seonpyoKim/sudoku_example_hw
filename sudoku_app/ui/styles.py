"""Color palette and Qt StyleSheet (QSS) definitions for the Sudoku Visualizer GUI."""

from PySide6.QtGui import QColor

# Board & Cell Color Palette
COLOR_BOARD_BG = QColor("#FFFFFF")
COLOR_ALT_BOX_BG = QColor("#F8FAFC")
COLOR_SELECTED_BG = QColor("#DBEAFE")
COLOR_SELECTED_BORDER = QColor("#2563EB")
COLOR_PEER_BG = QColor("#F1F5F9")
COLOR_SAME_DIGIT_BG = QColor("#E0E7FF")

# Visualization Step State Colors
COLOR_PROPAGATE_BG = QColor("#D1FAE5")
COLOR_PROPAGATE_TEXT = QColor("#047857")
COLOR_PROPAGATE_RING = QColor("#10B981")

COLOR_GUESS_BG = QColor("#FEF3C7")
COLOR_GUESS_TEXT = QColor("#B45309")
COLOR_GUESS_RING = QColor("#F59E0B")

COLOR_BACKTRACK_BG = QColor("#FEE2E2")
COLOR_BACKTRACK_RING = QColor("#EF4444")

COLOR_CONFLICT_BG = QColor("#FEE2E2")
COLOR_CONFLICT_TEXT = QColor("#DC2626")

# Typography & Grid Lines
COLOR_GIVEN_TEXT = QColor("#0F172A")
COLOR_USER_TEXT = QColor("#2563EB")
COLOR_CANDIDATE_TEXT = QColor("#64748B")
COLOR_GRID_THIN = QColor("#CBD5E1")
COLOR_GRID_THICK = QColor("#1E293B")
COLOR_BOARD_OUTER = QColor("#0F172A")

APP_STYLESHEET = """
QMainWindow, QWidget#RootContainer {
    background-color: #F1F5F9;
    color: #0F172A;
    font-family: "Malgun Gothic", "Segoe UI", sans-serif;
}

QLabel {
    color: #0F172A;
    background: transparent;
}

QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QLabel#AppTitle {
    font-size: 21px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#AppSubtitle {
    font-size: 12px;
    color: #475569;
}

QLabel#SectionTitle {
    font-size: 14px;
    font-weight: 700;
    color: #1E293B;
}

QLabel#MetricTitle {
    font-size: 11px;
    font-weight: 600;
    color: #64748B;
}

QLabel#MetricValue {
    font-size: 17px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#MetricValueAccent {
    font-size: 19px;
    font-weight: 800;
    color: #2563EB;
}

QLabel#MetricValueGreen {
    font-size: 17px;
    font-weight: 700;
    color: #059669;
}

QLabel#MetricValueAmber {
    font-size: 17px;
    font-weight: 700;
    color: #D97706;
}

QLabel#MetricValueRed {
    font-size: 17px;
    font-weight: 700;
    color: #DC2626;
}

QLabel#StepBanner {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 12px;
    color: #1E293B;
}

QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 13px;
    font-weight: 600;
    color: #1E293B;
}

QPushButton:hover {
    background-color: #F8FAFC;
    border-color: #94A3B8;
}

QPushButton:pressed {
    background-color: #E2E8F0;
}

QPushButton:disabled {
    background-color: #F1F5F9;
    color: #94A3B8;
    border-color: #E2E8F0;
}

QPushButton#PrimarySolveButton {
    background-color: #059669;
    border: 1px solid #047857;
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 700;
    padding: 10px 14px;
}

QPushButton#PrimarySolveButton:hover {
    background-color: #047857;
}

QPushButton#PrimarySolveButton:disabled {
    background-color: #A7F3D0;
    border-color: #A7F3D0;
    color: #FFFFFF;
}

QPushButton#AccentButton {
    background-color: #2563EB;
    border: 1px solid #1D4ED8;
    color: #FFFFFF;
}

QPushButton#AccentButton:hover {
    background-color: #1D4ED8;
}

QPushButton#AccentButton:disabled {
    background-color: #BFDBFE;
    border-color: #BFDBFE;
    color: #FFFFFF;
}

QPushButton#NumpadButton {
    min-width: 36px;
    min-height: 36px;
    padding: 4px 8px;
    font-size: 14px;
    font-weight: 700;
}

QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 13px;
    font-weight: 600;
    color: #0F172A;
}

QComboBox:hover {
    border-color: #94A3B8;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    selection-background-color: #DBEAFE;
    selection-color: #1D4ED8;
}

QProgressBar {
    background-color: #E2E8F0;
    border: none;
    border-radius: 7px;
    height: 15px;
    text-align: center;
    font-size: 10px;
    font-weight: 700;
    color: #0F172A;
}

QProgressBar::chunk {
    background-color: #2563EB;
    border-radius: 6px;
}

QSlider::groove:horizontal {
    border: none;
    height: 6px;
    background: #CBD5E1;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #2563EB;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #2563EB;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}

QCheckBox {
    font-size: 12px;
    font-weight: 600;
    color: #334155;
    spacing: 6px;
}
"""
