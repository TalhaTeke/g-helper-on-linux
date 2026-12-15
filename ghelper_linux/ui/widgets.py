"""Custom G-Helper style Qt6 widgets (ModeButton, SectionCard, FanCurveWidget)."""

from __future__ import annotations

from .qt import QtCore, QtGui, QtWidgets, Signal
from .theme import COLOR_CUSTOM, COLOR_STANDARD, ThemePalette, get_palette


class ModeButton(QtWidgets.QPushButton):
    """Toggle-style button with a crisp colored accent stripe when active (like RButton)."""

    def __init__(
        self,
        text: str = "",
        accent_color: str = COLOR_STANDARD,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._accent = accent_color
        self._activated = False
        self._palette = get_palette(True)
        self.setMinimumHeight(38)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self._apply_style()

    def set_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self._apply_style()

    def set_accent(self, color: str) -> None:
        self._accent = color
        self._apply_style()

    def set_activated(self, active: bool) -> None:
        self._activated = active
        self._apply_style()

    def is_activated(self) -> bool:
        return self._activated

    def _apply_style(self) -> None:
        p = self._palette
        if self._activated:
            self.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {p.button_main};
                    color: {p.fore_main};
                    border: 1.5px solid {self._accent};
                    border-bottom: 3.5px solid {self._accent};
                    border-radius: 5px;
                    padding: 6px 8px;
                    font-weight: 700;
                }}
                QPushButton:hover {{
                    background-color: {p.button_hover};
                }}
                """
            )
        else:
            self.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: {p.button_main};
                    color: {p.fore_main};
                    border: 1px solid {p.border_main};
                    border-radius: 5px;
                    padding: 6px 8px;
                    font-weight: 600;
                }}
                QPushButton:hover {{
                    background-color: {p.button_hover};
                }}
                QPushButton:disabled {{
                    color: {p.fore_muted};
                    background-color: {p.button_second};
                }}
                """
            )


class SectionCard(QtWidgets.QFrame):
    """Card container with icon, bold title, and optional right-aligned telemetry text."""

    def __init__(
        self,
        title: str,
        icon: QtGui.QIcon | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("SectionCard")
        self._root = QtWidgets.QVBoxLayout(self)
        self._root.setContentsMargins(12, 10, 12, 10)
        self._root.setSpacing(8)

        header = QtWidgets.QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        self.icon_label = QtWidgets.QLabel()
        self.icon_label.setFixedSize(20, 20)
        if icon is not None:
            self.icon_label.setPixmap(icon.pixmap(18, 18))

        self.title_label = QtWidgets.QLabel(title)
        self.title_label.setObjectName("SectionTitle")

        self.telemetry_label = QtWidgets.QLabel("")
        self.telemetry_label.setObjectName("TelemetryLabel")
        self.telemetry_label.setAlignment(
            QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter
        )

        header.addWidget(self.icon_label)
        header.addWidget(self.title_label)
        header.addStretch(1)
        header.addWidget(self.telemetry_label)

        self._root.addLayout(header)

        self.body = QtWidgets.QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(6)
        self._root.addLayout(self.body)

    def set_icon(self, icon: QtGui.QIcon) -> None:
        self.icon_label.setPixmap(icon.pixmap(18, 18))

    def set_title(self, text: str) -> None:
        self.title_label.setText(text)

    def set_telemetry(self, text: str) -> None:
        self.telemetry_label.setText(text)


class FanCurveWidget(QtWidgets.QWidget):
    """Interactive 8-point fan curve editor (30-100C vs 0-100%) modeled after RChart."""

    curve_changed = Signal(list)

    MIN_TEMP = 30
    MAX_TEMP = 100

    def __init__(
        self,
        title: str,
        line_color: str = COLOR_STANDARD,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.title = title
        self.line_color = line_color
        self._palette = get_palette(True)
        self._points: list[tuple[int, int]] = [
            (30, 0), (45, 10), (55, 25), (65, 40), (75, 55), (85, 75), (92, 90), (98, 100)
        ]
        self._drag_index: int | None = None
        self.setMinimumSize(240, 175)
        self.setMouseTracking(True)

    def set_theme(self, palette: ThemePalette) -> None:
        self._palette = palette
        self.update()

    def set_points(self, points: list[tuple[int, int]]) -> None:
        self._points = [(int(t), int(p)) for t, p in points[:8]]
        self.update()

    def points(self) -> list[tuple[int, int]]:
        return list(self._points)

    def _plot_rect(self) -> QtCore.QRectF:
        return QtCore.QRectF(36, 24, max(60, self.width() - 50), max(60, self.height() - 48))

    def _to_pixel(self, temp: int, pct: int) -> QtCore.QPointF:
        r = self._plot_rect()
        x = r.left() + ((temp - self.MIN_TEMP) / (self.MAX_TEMP - self.MIN_TEMP)) * r.width()
        y = r.bottom() - (pct / 100.0) * r.height()
        return QtCore.QPointF(x, y)

    def _from_pixel(self, pos: QtCore.QPointF) -> tuple[int, int]:
        r = self._plot_rect()
        tx = (pos.x() - r.left()) / max(1.0, r.width())
        py = (r.bottom() - pos.y()) / max(1.0, r.height())
        temp = round(self.MIN_TEMP + max(0.0, min(1.0, tx)) * (self.MAX_TEMP - self.MIN_TEMP))
        pct = round(max(0.0, min(1.0, py)) * 100.0)
        return temp, pct

    def paintEvent(self, _event: QtGui.QPaintEvent) -> None:
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)

        pal = self._palette
        p.fillRect(self.rect(), QtGui.QColor(pal.chart_main))
        p.setPen(QtGui.QPen(QtGui.QColor(pal.border_main), 1))
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 5, 5)

        # Title
        p.setPen(QtGui.QColor(pal.fore_main))
        font = p.font()
        font.setBold(True)
        font.setPointSize(9)
        p.setFont(font)
        p.drawText(QtCore.QRect(10, 4, self.width() - 20, 18), QtCore.Qt.AlignmentFlag.AlignLeft, self.title)

        r = self._plot_rect()
        grid_pen = QtGui.QPen(QtGui.QColor(pal.chart_grid), 1, QtCore.Qt.PenStyle.DotLine)
        label_font = QtGui.QFont(font)
        label_font.setBold(False)
        label_font.setPointSize(7)
        p.setFont(label_font)

        for pct in (0, 25, 50, 75, 100):
            y = r.bottom() - (pct / 100.0) * r.height()
            p.setPen(grid_pen)
            p.drawLine(QtCore.QPointF(r.left(), y), QtCore.QPointF(r.right(), y))
            p.setPen(QtGui.QColor(pal.fore_muted))
            p.drawText(QtCore.QRect(2, round(y - 7), 30, 14), QtCore.Qt.AlignmentFlag.AlignRight, f"{pct}%")

        for temp in (30, 50, 70, 90, 100):
            x = r.left() + ((temp - self.MIN_TEMP) / (self.MAX_TEMP - self.MIN_TEMP)) * r.width()
            p.setPen(grid_pen)
            p.drawLine(QtCore.QPointF(x, r.top()), QtCore.QPointF(x, r.bottom()))
            p.setPen(QtGui.QColor(pal.fore_muted))
            p.drawText(QtCore.QRect(round(x - 14), round(r.bottom() + 3), 28, 14), QtCore.Qt.AlignmentFlag.AlignCenter, f"{temp}°")

        # Curve polyline & fill
        if len(self._points) >= 2:
            coords = [self._to_pixel(t, pct) for t, pct in self._points]
            poly = QtGui.QPolygonF(coords)
            fill_poly = QtGui.QPolygonF(coords)
            fill_poly.append(QtCore.QPointF(coords[-1].x(), r.bottom()))
            fill_poly.append(QtCore.QPointF(coords[0].x(), r.bottom()))

            fill_color = QtGui.QColor(self.line_color)
            fill_color.setAlpha(40)
            p.setBrush(fill_color)
            p.setPen(QtCore.Qt.PenStyle.NoPen)
            p.drawPolygon(fill_poly)

            p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            p.setPen(QtGui.QPen(QtGui.QColor(self.line_color), 2.2))
            p.drawPolyline(poly)

            for idx, pt in enumerate(coords):
                is_active = idx == self._drag_index
                p.setBrush(QtGui.QColor(COLOR_CUSTOM if is_active else self.line_color))
                p.setPen(QtGui.QPen(QtGui.QColor(pal.fore_main), 1.2))
                radius = 5.5 if is_active else 4.2
                p.drawEllipse(pt, radius, radius)

        p.end()

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            pos = event.position()
            best_i = None
            best_dist = 18.0
            for i, (t, pct) in enumerate(self._points):
                pt = self._to_pixel(t, pct)
                dist = ((pt.x() - pos.x()) ** 2 + (pt.y() - pos.y()) ** 2) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_i = i
            self._drag_index = best_i
            self.update()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:
        if self._drag_index is None:
            return
        temp, pct = self._from_pixel(event.position())
        i = self._drag_index

        min_t = self.MIN_TEMP if i == 0 else self._points[i - 1][0] + 1
        max_t = self.MAX_TEMP if i == len(self._points) - 1 else self._points[i + 1][0] - 1
        temp = max(min_t, min(max_t, temp))

        min_p = 0 if i == 0 else self._points[i - 1][1]
        max_p = 100 if i == len(self._points) - 1 else self._points[i + 1][1]
        pct = max(min_p, min(max_p, pct))

        self._points[i] = (temp, pct)
        self.setToolTip(f"{temp}°C → {pct}%")
        self.update()
        self.curve_changed.emit(self.points())

    def mouseReleaseEvent(self, _event: QtGui.QMouseEvent) -> None:
        self._drag_index = None
        self.update()
