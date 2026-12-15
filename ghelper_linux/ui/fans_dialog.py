"""Fans + Power dialog matching G-Helper's Fans window."""

from __future__ import annotations

from typing import Callable

from ..backends.performance import DEFAULT_CURVES, PerformanceBackend
from ..config import AppConfig
from ..i18n import Translator
from .icons import make_section_icon
from .qt import QtCore, QtWidgets
from .theme import COLOR_ECO, COLOR_STANDARD, COLOR_TURBO, ThemePalette
from .widgets import SectionCard, FanCurveWidget


class FansDialog(QtWidgets.QDialog):
    """Interactive fan curve editor and CPU power limit configuration."""

    def __init__(
        self,
        config: AppConfig,
        translator: Translator,
        perf_backend: PerformanceBackend,
        palette: ThemePalette,
        on_apply_callback: Callable[[], None] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.t = translator
        self.perf = perf_backend
        self.palette = palette
        self.on_apply_callback = on_apply_callback
        self._current_mode = self.config.get_int("performance_mode", 0)

        self.setWindowTitle(self.t.tr("fans_title"))
        self.setMinimumWidth(680)
        self._build_ui()
        self.apply_theme(palette)
        self.load_mode(self._current_mode)

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        # Header row: Mode selector + Factory Reset
        top_row = QtWidgets.QHBoxLayout()
        self.combo_mode = QtWidgets.QComboBox()
        self.combo_mode.addItem(self.t.tr("balanced"), 0)
        self.combo_mode.addItem(self.t.tr("turbo"), 1)
        self.combo_mode.addItem(self.t.tr("silent"), 2)
        self.combo_mode.currentIndexChanged.connect(self._on_mode_selected)

        self.btn_reset = QtWidgets.QPushButton(self.t.tr("reset"))
        self.btn_reset.setObjectName("SecondaryButton")
        self.btn_reset.clicked.connect(self._on_reset_curves)

        top_row.addWidget(self.combo_mode, 1)
        top_row.addWidget(self.btn_reset)
        root.addLayout(top_row)

        # Fan Curves Card
        self.card_fans = SectionCard(
            self.t.tr("fan_curves"),
            make_section_icon("fan", self.palette.fore_main),
        )
        charts_layout = QtWidgets.QHBoxLayout()
        charts_layout.setSpacing(8)

        self.chart_cpu = FanCurveWidget(self.t.tr("cpu_fan"), COLOR_STANDARD)
        self.chart_gpu = FanCurveWidget(self.t.tr("gpu_fan"), COLOR_TURBO)
        self.chart_mid = FanCurveWidget(self.t.tr("mid_fan"), COLOR_ECO)

        for chart in (self.chart_cpu, self.chart_gpu, self.chart_mid):
            chart.curve_changed.connect(self._on_curve_edited)
            charts_layout.addWidget(chart)

        self.card_fans.body.addLayout(charts_layout)

        self.check_apply_fans = QtWidgets.QCheckBox(self.t.tr("apply_fan_curve"))
        self.check_apply_fans.toggled.connect(self._on_apply_fans_toggled)
        self.card_fans.body.addWidget(self.check_apply_fans)
        root.addWidget(self.card_fans)

        # Power Limits + OS Power Profile Card
        self.card_power = SectionCard(
            self.t.tr("power_limits"),
            make_section_icon("cpu", self.palette.fore_main),
        )

        self.slider_pl1, self.lbl_pl1_val = self._make_watt_row(self.t.tr("cpu_pl1"), 10, 140, 45)
        self.slider_pl2, self.lbl_pl2_val = self._make_watt_row(self.t.tr("cpu_pl2"), 15, 175, 65)
        self.slider_fppt, self.lbl_fppt_val = self._make_watt_row(self.t.tr("cpu_fppt"), 15, 175, 80)

        profile_row = QtWidgets.QHBoxLayout()
        self.lbl_power_mode = QtWidgets.QLabel(self.t.tr("power_mode"))
        self.combo_power_profile = QtWidgets.QComboBox()
        self.combo_power_profile.addItem("Power Saver (power-saver)", "power-saver")
        self.combo_power_profile.addItem("Balanced (balanced)", "balanced")
        self.combo_power_profile.addItem("Performance (performance)", "performance")
        self.combo_power_profile.currentIndexChanged.connect(self._on_power_profile_changed)
        profile_row.addWidget(self.lbl_power_mode)
        profile_row.addWidget(self.combo_power_profile, 1)
        self.card_power.body.addLayout(profile_row)

        toggles_row = QtWidgets.QHBoxLayout()
        self.check_boost = QtWidgets.QCheckBox(self.t.tr("cpu_boost"))
        self.check_boost.setChecked(True)
        self.check_apply_power = QtWidgets.QCheckBox(self.t.tr("apply_power_limits"))
        toggles_row.addWidget(self.check_boost)
        toggles_row.addWidget(self.check_apply_power)
        toggles_row.addStretch(1)
        self.card_power.body.addLayout(toggles_row)

        root.addWidget(self.card_power)

        # Bottom action buttons
        btn_row = QtWidgets.QHBoxLayout()
        self.lbl_status = QtWidgets.QLabel("")
        self.lbl_status.setObjectName("SubTip")
        self.btn_apply = QtWidgets.QPushButton(self.t.tr("apply"))
        self.btn_apply.clicked.connect(self._on_apply_clicked)
        self.btn_close = QtWidgets.QPushButton(self.t.tr("close"))
        self.btn_close.setObjectName("SecondaryButton")
        self.btn_close.clicked.connect(self.close)
        btn_row.addWidget(self.lbl_status, 1)
        btn_row.addWidget(self.btn_apply)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

    def _make_watt_row(
        self, title: str, min_w: int, max_w: int, default_w: int
    ) -> tuple[QtWidgets.QSlider, QtWidgets.QLabel]:
        row = QtWidgets.QHBoxLayout()
        lbl = QtWidgets.QLabel(title)
        lbl.setMinimumWidth(190)
        slider = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        slider.setRange(min_w, max_w)
        slider.setValue(default_w)
        val_lbl = QtWidgets.QLabel(f"{default_w}W")
        val_lbl.setMinimumWidth(46)
        val_lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
        slider.valueChanged.connect(lambda v, l=val_lbl: l.setText(f"{v}W"))
        row.addWidget(lbl)
        row.addWidget(slider, 1)
        row.addWidget(val_lbl)
        self.card_power.body.addLayout(row)
        return slider, val_lbl

    def apply_theme(self, palette: ThemePalette) -> None:
        self.palette = palette
        self.chart_cpu.set_theme(palette)
        self.chart_gpu.set_theme(palette)
        self.chart_mid.set_theme(palette)
        self.card_fans.set_icon(make_section_icon("fan", palette.fore_main))
        self.card_power.set_icon(make_section_icon("cpu", palette.fore_main))

    def load_mode(self, mode: int) -> None:
        self._current_mode = mode if mode in (0, 1, 2) else 0
        idx = self.combo_mode.findData(self._current_mode)
        if idx >= 0:
            self.combo_mode.blockSignals(True)
            self.combo_mode.setCurrentIndex(idx)
            self.combo_mode.blockSignals(False)

        defaults = DEFAULT_CURVES[self._current_mode]
        self.chart_cpu.set_points(self.config.get_fan_curve(self._current_mode, "CPU") or defaults["CPU"])
        self.chart_gpu.set_points(self.config.get_fan_curve(self._current_mode, "GPU") or defaults["GPU"])
        self.chart_mid.set_points(self.config.get_fan_curve(self._current_mode, "Mid") or defaults["Mid"])

        self.check_apply_fans.blockSignals(True)
        self.check_apply_fans.setChecked(self.config.get_mode_int("auto_fans", 0, self._current_mode) == 1)
        self.check_apply_fans.blockSignals(False)

        self.check_apply_power.blockSignals(True)
        self.check_apply_power.setChecked(self.config.get_mode_int("auto_power", 0, self._current_mode) == 1)
        self.check_apply_power.blockSignals(False)

        default_pl1 = {0: 45, 1: 80, 2: 25}[self._current_mode]
        default_pl2 = {0: 65, 1: 115, 2: 35}[self._current_mode]
        default_fppt = {0: 80, 1: 130, 2: 45}[self._current_mode]

        self.slider_pl1.setValue(max(10, self.config.get_mode_int("limit_slow", default_pl1, self._current_mode)))
        self.slider_pl2.setValue(max(15, self.config.get_mode_int("limit_fast", default_pl2, self._current_mode)))
        self.slider_fppt.setValue(max(15, self.config.get_mode_int("limit_total", default_fppt, self._current_mode)))

        default_pp = {0: "balanced", 1: "performance", 2: "power-saver"}[self._current_mode]
        pp = self.config.get_string(f"powermode_{self._current_mode}", default_pp)
        pp_idx = self.combo_power_profile.findData(pp)
        if pp_idx >= 0:
            self.combo_power_profile.blockSignals(True)
            self.combo_power_profile.setCurrentIndex(pp_idx)
            self.combo_power_profile.blockSignals(False)

        boost = self.perf.get_cpu_boost()
        if boost is not None:
            self.check_boost.setChecked(boost)

    def _on_mode_selected(self) -> None:
        mode = self.combo_mode.currentData()
        if mode is not None:
            self.load_mode(int(mode))

    def _on_curve_edited(self, _points: list) -> None:
        self.config.set_fan_curve(self._current_mode, "CPU", self.chart_cpu.points())
        self.config.set_fan_curve(self._current_mode, "GPU", self.chart_gpu.points())
        self.config.set_fan_curve(self._current_mode, "Mid", self.chart_mid.points())

    def _on_apply_fans_toggled(self, checked: bool) -> None:
        self.config.set_mode("auto_fans", 1 if checked else 0, self._current_mode)

    def _on_power_profile_changed(self) -> None:
        pp = self.combo_power_profile.currentData()
        if pp:
            self.config.set_mode("powermode", str(pp), self._current_mode)
            self.perf.set_os_power_profile(str(pp))

    def _on_reset_curves(self) -> None:
        defaults = DEFAULT_CURVES[self._current_mode]
        self.chart_cpu.set_points(defaults["CPU"])
        self.chart_gpu.set_points(defaults["GPU"])
        self.chart_mid.set_points(defaults["Mid"])
        self._on_curve_edited([])
        self.check_apply_fans.setChecked(False)
        ok, msg = self.perf.reset_fan_curves(self._current_mode)
        self.lbl_status.setText("Factory curves restored" if ok else msg)

    def _on_apply_clicked(self) -> None:
        m = self._current_mode
        self._on_curve_edited([])
        self.config.set_mode("auto_fans", 1 if self.check_apply_fans.isChecked() else 0, m)
        self.config.set_mode("auto_power", 1 if self.check_apply_power.isChecked() else 0, m)
        self.config.set_mode("limit_slow", self.slider_pl1.value(), m)
        self.config.set_mode("limit_fast", self.slider_pl2.value(), m)
        self.config.set_mode("limit_total", self.slider_fppt.value(), m)

        messages: list[str] = []
        if self.check_apply_fans.isChecked():
            ok_c, msg_c = self.perf.apply_fan_curve(m, "CPU", self.chart_cpu.points())
            self.perf.apply_fan_curve(m, "GPU", self.chart_gpu.points())
            self.perf.apply_fan_curve(m, "Mid", self.chart_mid.points())
            messages.append(f"Fans: {msg_c}" if ok_c else f"Fans: {msg_c}")

        if self.check_apply_power.isChecked():
            ok_p, msg_p = self.perf.set_power_limits(
                self.slider_pl1.value(),
                self.slider_pl2.value(),
                self.slider_fppt.value(),
            )
            messages.append(f"Power: {msg_p}" if ok_p else f"Power: {msg_p}")

        self.perf.set_cpu_boost(self.check_boost.isChecked())
        pp = self.combo_power_profile.currentData()
        if pp:
            self.perf.set_os_power_profile(str(pp))

        self.lbl_status.setText(" | ".join(messages) if messages else "Saved")
        if self.on_apply_callback:
            self.on_apply_callback()
