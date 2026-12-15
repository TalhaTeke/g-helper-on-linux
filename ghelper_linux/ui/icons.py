"""Vector QPainter icons matching G-Helper's clean minimalist visual language."""

from __future__ import annotations

from .qt import QtCore, QtGui
from .theme import COLOR_ECO, COLOR_STANDARD, COLOR_TURBO


def _new_pixmap(size: int) -> tuple[QtGui.QPixmap, QtGui.QPainter]:
    pm = QtGui.QPixmap(size, size)
    pm.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pm)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    return pm, painter


def make_section_icon(kind: str, color: str = "#f0f0f0", size: int = 20) -> QtGui.QIcon:
    pm, p = _new_pixmap(size)
    pen = QtGui.QPen(QtGui.QColor(color), 1.7)
    pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)

    m = 3.0
    w = size - 2 * m
    if kind == "cpu":
        p.drawRoundedRect(QtCore.QRectF(m + 2, m + 2, w - 4, w - 4), 2, 2)
        p.drawRect(QtCore.QRectF(m + 5, m + 5, w - 10, w - 10))
        for off in (0.3, 0.7):
            x = m + w * off
            p.drawLine(QtCore.QPointF(x, m), QtCore.QPointF(x, m + 2))
            p.drawLine(QtCore.QPointF(x, size - m - 2), QtCore.QPointF(x, size - m))
    elif kind == "gpu":
        p.drawRoundedRect(QtCore.QRectF(m, m + 3, w, w - 6), 2.5, 2.5)
        p.drawEllipse(QtCore.QPointF(size * 0.42, size * 0.5), 3.2, 3.2)
        p.drawEllipse(QtCore.QPointF(size * 0.70, size * 0.5), 2.2, 2.2)
    elif kind == "screen":
        p.drawRoundedRect(QtCore.QRectF(m, m + 1, w, w - 5), 2, 2)
        p.drawLine(QtCore.QPointF(size * 0.35, size - m - 1), QtCore.QPointF(size * 0.65, size - m - 1))
        p.drawLine(QtCore.QPointF(size * 0.5, size - m - 4), QtCore.QPointF(size * 0.5, size - m - 1))
    elif kind == "keyboard":
        p.drawRoundedRect(QtCore.QRectF(m, m + 3, w, w - 6), 2, 2)
        for row_y in (size * 0.44, size * 0.60):
            p.drawLine(QtCore.QPointF(m + 3, row_y), QtCore.QPointF(size - m - 3, row_y))
    elif kind == "battery":
        p.drawRoundedRect(QtCore.QRectF(m, m + 4, w - 2.5, w - 8), 2, 2)
        p.drawLine(QtCore.QPointF(size - m - 1.5, size * 0.4), QtCore.QPointF(size - m - 1.5, size * 0.6))
        p.setBrush(QtGui.QColor(COLOR_ECO))
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.drawRoundedRect(QtCore.QRectF(m + 2.2, m + 6.2, (w - 7) * 0.75, w - 12.4), 1, 1)
    elif kind == "fan":
        c = size / 2.0
        p.drawEllipse(QtCore.QPointF(c, c), 2.2, 2.2)
        for angle in (0, 120, 240):
            p.save()
            p.translate(c, c)
            p.rotate(angle)
            p.drawArc(QtCore.QRectF(-2, -w * 0.45, 5.5, w * 0.42), 0, 180 * 16)
            p.restore()
    p.end()
    return QtGui.QIcon(pm)


def make_tray_icon(gpu_mode: int = 1, size: int = 64) -> QtGui.QIcon:
    """Draws G-Helper's iconic stylized 'G' emblem tinted by GPU mode."""
    color_hex = {
        0: COLOR_ECO,
        1: COLOR_STANDARD,
        2: COLOR_TURBO,
    }.get(gpu_mode, COLOR_STANDARD)

    pm, p = _new_pixmap(size)
    bg = QtGui.QColor("#1e1e1e")
    accent = QtGui.QColor(color_hex)

    p.setBrush(bg)
    p.setPen(QtGui.QPen(accent, 4.0))
    p.drawRoundedRect(QtCore.QRectF(4, 4, size - 8, size - 8), 14, 14)

    font = QtGui.QFont("Segoe UI", int(size * 0.48), QtGui.QFont.Weight.Bold)
    p.setFont(font)
    p.setPen(accent)
    p.drawText(QtCore.QRectF(0, -1, size, size), QtCore.Qt.AlignmentFlag.AlignCenter, "G")
    p.end()
    return QtGui.QIcon(pm)
