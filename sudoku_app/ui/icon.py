"""Programmatic Sudoku application icon renderer and multi-resolution Windows .ico writer."""

from __future__ import annotations

from pathlib import Path
import struct

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QPainter, QPen, QPixmap


def render_icon_image(size: int = 256) -> QImage:
    """Render a crisp anti-aliased Sudoku 3x3 badge icon at `size` x `size` pixels."""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    pad = size * 0.06
    radius = size * 0.18
    outer_rect = QRectF(pad, pad, size - 2 * pad, size - 2 * pad)

    # Outer dark slate card background
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0F172A"))
    painter.drawRoundedRect(outer_rect, radius, radius)

    # Inner board inset
    inset = size * 0.14
    board_side = size - 2 * inset
    cell = board_side / 3.0
    board_rect = QRectF(inset, inset, board_side, board_side)

    painter.setBrush(QColor("#FFFFFF"))
    inner_radius = size * 0.08
    painter.drawRoundedRect(board_rect, inner_radius, inner_radius)

    # Highlight colored solver tiles (emerald propagate + amber MRV + blue given)
    tile_colors: dict[tuple[int, int], str] = {
        (0, 1): "#D1FAE5",
        (1, 2): "#D1FAE5",
        (2, 0): "#D1FAE5",
        (0, 2): "#FEF3C7",
        (2, 1): "#DBEAFE",
    }
    for (r, c), hex_color in tile_colors.items():
        t_rect = QRectF(inset + c * cell + 1, inset + r * cell + 1, cell - 2, cell - 2)
        painter.fillRect(t_rect, QColor(hex_color))

    # Draw representative digits on medium/large icon sizes
    if size >= 32:
        font = QFont("Segoe UI", max(7, int(cell * 0.52)))
        font.setWeight(QFont.Weight.Black)
        painter.setFont(font)
        sample_digits: dict[tuple[int, int], tuple[str, str]] = {
            (0, 0): ("8", "#0F172A"),
            (0, 1): ("1", "#047857"),
            (0, 2): ("6", "#B45309"),
            (1, 1): ("5", "#0F172A"),
            (1, 2): ("9", "#047857"),
            (2, 0): ("4", "#047857"),
            (2, 1): ("3", "#1D4ED8"),
            (2, 2): ("2", "#0F172A"),
        }
        for (r, c), (text, fg) in sample_digits.items():
            c_rect = QRectF(inset + c * cell, inset + r * cell, cell, cell)
            painter.setPen(QColor(fg))
            painter.drawText(c_rect, Qt.AlignmentFlag.AlignCenter, text)

    # Grid lines inside the 3x3 badge
    grid_pen = QPen(QColor("#1E293B"), max(1.2, size * 0.022))
    painter.setPen(grid_pen)
    for i in (1, 2):
        x = inset + i * cell
        y = inset + i * cell
        painter.drawLine(QPointF(x, inset), QPointF(x, inset + board_side))
        painter.drawLine(QPointF(inset, y), QPointF(inset + board_side, y))

    border_pen = QPen(QColor("#2563EB"), max(1.5, size * 0.03))
    painter.setPen(border_pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(board_rect, inner_radius, inner_radius)

    painter.end()
    return img


def create_app_icon() -> QIcon:
    """Create a multi-DPI QIcon for the window title bar and Windows taskbar."""
    icon = QIcon()
    for sz in (16, 32, 48, 64, 256):
        icon.addPixmap(QPixmap.fromImage(render_icon_image(sz)))
    return icon


def save_multi_size_ico(
    output_path: str | Path,
    sizes: tuple[int, ...] = (256, 64, 48, 32, 16),
) -> Path:
    """Write a multi-resolution 32-bit PNG-compressed Windows .ico file without Pillow."""
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    png_blobs: list[tuple[int, bytes]] = []
    for sz in sizes:
        img = render_icon_image(sz)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, "PNG")
        png_blobs.append((sz, bytes(buf.data())))
        buf.close()

    header = struct.pack("<HHH", 0, 1, len(png_blobs))
    offset = 6 + 16 * len(png_blobs)
    entries = bytearray()
    payload = bytearray()

    for sz, data in png_blobs:
        dim = 0 if sz >= 256 else sz
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                dim,         # width (0 means 256)
                dim,         # height (0 means 256)
                0,           # color palette count
                0,           # reserved
                1,           # color planes
                32,          # bits per pixel
                len(data),   # image byte size
                offset,      # byte offset from file start
            )
        )
        payload.extend(data)
        offset += len(data)

    dest.write_bytes(header + bytes(entries) + bytes(payload))
    return dest
