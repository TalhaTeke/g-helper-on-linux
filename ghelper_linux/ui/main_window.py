"""Compact main G-Helper window modeled directly after SettingsForm."""

from __future__ import annotations

from typing import Callable

from ..backends.sensors import SensorSnapshot
from ..config import AppConfig
from ..i18n import Translator
from .icons import make_section_icon
from .qt import QtCore, QtGui, QtWidgets
from .theme import (
    COLOR_ECO,
    COLOR_STANDARD,
    COLOR_TURBO,
    ThemePalette,
    build_stylesheet,
    get_palette,
)
from .widgets import ModeButton, SectionCard


class MainWindow(QtWidgets.QWidget):
    """Main G-Helper control panel matching the Windows SettingsForm layout."""

    def __init__(
        self,
        config: AppConfig,
        translator: Translator,
        model_name: str,
        callbacks: dict[str, Callable],
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.t = translator
        self.model_name = model_name
        self.cb = callbacks
        self.palette = get_palette(self.config.get_string("ui_mode", "dark") != "light")

        self.setWindowTitle("G-Helper")
        self.setFixedWidth(430)
        self.setWindowFlags(
            QtCore.Qt.WindowType.Window
            | QtCore.Qt.WindowType.WindowCloseButtonHint
            | QtCore.Qt.WindowType.WindowMinimizeButtonHint
        )

        self._all_mode_buttons: list[ModeButton] = []
        self._build_ui()
        self.apply_theme()
        self.retranslate()

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # Header bar
        header = QtWidgets.QHBoxLayout()
        header.setContentsMargins(4, 0, 4, 2)
        self.lbl_app_title = QtWidgets.QLabel("G-Helper")
        font = self.lbl_app_title.font()
        font.setPointSize(11)
        font.setBold(True)
        self.lbl_app_title.setFont(font)

        self.lbl_model = QtWidgets.QLabel(self.model_name)
        self.lbl_model.setObjectName("SubTip")
        self.lbl_model.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)

        header.addWidget(self.lbl_app_title)
        header.addStretch(1)
        header.addWidget(self.lbl_model)
        root.addLayout(header)

        # Notice banner if hardware sysfs/dbus is absent
        self.lbl_notice = QtWidgets.QLabel("")
        self.lbl_notice.setObjectName("SubTip")
        self.lbl_notice.setWordWrap(True)
        self.lbl_notice.hide()
        root.addWidget(self.lbl_notice)

        # 1. Performance Mode Card
        self.card_perf = SectionCard(self.t.tr("performance_mode"))
        perf_grid = QtWidgets.QHBoxLayout()
        perf_grid.setSpacing(6)
        self.btn_silent = ModeButton(self.t.tr("silent"), COLOR_ECO)
        self.btn_balanced = ModeButton(self.t.tr("balanced"), COLOR_STANDARD)
        self.btn_turbo = ModeButton(self.t.tr("turbo"), COLOR_TURBO)
        for btn, mode in ((self.btn_silent, 2), (self.btn_balanced, 0), (self.btn_turbo, 1)):
            btn.clicked.connect(lambda _=False, m=mode: self.cb["set_perf_mode"](m))
            perf_grid.addWidget(btn)
            self._all_mode_buttons.append(btn)
        self.card_perf.body.addLayout(perf_grid)

        self.btn_fans = QtWidgets.QPushButton(self.t.tr("fans_power"))
        self.btn_fans.setObjectName("SecondaryButton")
        self.btn_fans.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.btn_fans.clicked.connect(self.cb["open_fans"])
        self.card_perf.body.addWidget(self.btn_fans)
        root.addWidget(self.card_perf)

        # 2. GPU Mode Card
        self.card_gpu = SectionCard(self.t.tr("gpu_mode"))
        gpu_grid = QtWidgets.QHBoxLayout()
        gpu_grid.setSpacing(6)
        self.btn_eco = ModeButton(self.t.tr("eco"), COLOR_ECO)
        self.btn_standard = ModeButton(self.t.tr("standard"), COLOR_STANDARD)
        self.btn_ultimate = ModeButton(self.t.tr("ultimate"), COLOR_TURBO)
        self.btn_optimized = ModeButton(self.t.tr("optimized"), COLOR_ECO)

        self.btn_eco.clicked.connect(lambda: self.cb["set_gpu_mode"](0, False))
        self.btn_standard.clicked.connect(lambda: self.cb["set_gpu_mode"](1, False))
        self.btn_ultimate.clicked.connect(lambda: self.cb["set_gpu_mode"](2, False))
        self.btn_optimized.clicked.connect(lambda: self.cb["set_gpu_mode"](-1, True))

        for btn in (self.btn_eco, self.btn_standard, self.btn_ultimate, self.btn_optimized):
            gpu_grid.addWidget(btn)
            self._all_mode_buttons.append(btn)
        self.card_gpu.body.addLayout(gpu_grid)

        gpu_sub_row = QtWidgets.QHBoxLayout()
        self.lbl_gpu_tip = QtWidgets.QLabel(self.t.tr("auto_gpu_tip"))
        self.lbl_gpu_tip.setObjectName("SubTip")
        self.lbl_gpu_tip.hide()
        self.btn_kill_gpu = QtWidgets.QPushButton(self.t.tr("stop_gpu_apps"))
        self.btn_kill_gpu.setObjectName("SecondaryButton")
        self.btn_kill_gpu.clicked.connect(self.cb["kill_gpu_apps"])
        gpu_sub_row.addWidget(self.lbl_gpu_tip, 1)
        gpu_sub_row.addWidget(self.btn_kill_gpu)
        self.card_gpu.body.addLayout(gpu_sub_row)
        root.addWidget(self.card_gpu)

        # 3. Laptop Screen Card
        self.card_screen = SectionCard(self.t.tr("laptop_screen"))
        screen_grid = QtWidgets.QHBoxLayout()
        screen_grid.setSpacing(6)
        self.btn_screen_auto = ModeButton(self.t.tr("auto_mode"), COLOR_STANDARD)
        self.btn_60hz = ModeButton("60Hz", COLOR_STANDARD)
        self.btn_maxhz = ModeButton("144Hz", COLOR_STANDARD)
        self.btn_overdrive = ModeButton(self.t.tr("overdrive"), COLOR_STANDARD)

        self.btn_screen_auto.clicked.connect(self.cb["toggle_screen_auto"])
        self.btn_60hz.clicked.connect(lambda: self.cb["set_refresh"](60))
        self.btn_maxhz.clicked.connect(self.cb["set_max_refresh"])
        self.btn_overdrive.clicked.connect(self.cb["toggle_overdrive"])

        for btn in (self.btn_screen_auto, self.btn_60hz, self.btn_maxhz, self.btn_overdrive):
            screen_grid.addWidget(btn)
            self._all_mode_buttons.append(btn)
        self.card_screen.body.addLayout(screen_grid)
        root.addWidget(self.card_screen)

        # 4. Laptop Keyboard Card
        self.card_kbd = SectionCard(self.t.tr("keyboard"))
        kbd_grid = QtWidgets.QHBoxLayout()
        kbd_grid.setSpacing(6)

        self.combo_aura = QtWidgets.QComboBox()
        self.combo_aura.addItem(self.t.tr("aura_static"), "static")
        self.combo_aura.addItem(self.t.tr("aura_breathe"), "breathe")
        self.combo_aura.addItem(self.t.tr("aura_cycle"), "cycle")
        self.combo_aura.addItem(self.t.tr("aura_rainbow"), "rainbow")
        self.combo_aura.addItem(self.t.tr("aura_strobe"), "strobe")
        self.combo_aura.currentIndexChanged.connect(self._on_aura_changed)

        self.btn_kbd_color = QtWidgets.QPushButton(self.t.tr("color"))
        self.btn_kbd_color.clicked.connect(self._on_pick_color)

        self.btn_fn_lock = ModeButton(self.t.tr("fn_lock"), COLOR_STANDARD)
        self.btn_fn_lock.setMinimumHeight(32)
        self.btn_fn_lock.clicked.connect(self.cb["toggle_fn_lock"])
        self._all_mode_buttons.append(self.btn_fn_lock)

        self.btn_extra = QtWidgets.QPushButton(self.t.tr("extra"))
        self.btn_extra.setObjectName("SecondaryButton")
        self.btn_extra.clicked.connect(self.cb["open_extra"])

        kbd_grid.addWidget(self.combo_aura, 2)
        kbd_grid.addWidget(self.btn_kbd_color, 1)
        kbd_grid.addWidget(self.btn_fn_lock, 1)
        kbd_grid.addWidget(self.btn_extra, 1)
        self.card_kbd.body.addLayout(kbd_grid)
        root.addWidget(self.card_kbd)

        # 5. Battery Charge Limit Card
        self.card_battery = SectionCard(self.t.tr("battery_limit"))
        bat_row = QtWidgets.QHBoxLayout()
        bat_row.setSpacing(8)
        self.slider_battery = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_battery.setRange(40, 100)
        self.slider_battery.setSingleStep(5)
        self.slider_battery.setPageStep(10)
        self.slider_battery.setValue(self.config.get_int("charge_limit", 80))
        self.slider_battery.valueChanged.connect(self._on_battery_slider_moved)
        self.slider_battery.sliderReleased.connect(self._on_battery_slider_committed)

        self.lbl_bat_limit = QtWidgets.QLabel(f"{self.slider_battery.value()}%")
        self.lbl_bat_limit.setMinimumWidth(40)
        self.lbl_bat_limit.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)

        self.btn_bat_full = QtWidgets.QPushButton(self.t.tr("charge_full_once"))
        self.btn_bat_full.setObjectName("SecondaryButton")
        self.btn_bat_full.setMaximumWidth(56)
        self.btn_bat_full.clicked.connect(lambda: self._set_battery_limit(100))

        bat_row.addWidget(self.slider_battery, 1)
        bat_row.addWidget(self.lbl_bat_limit)
        bat_row.addWidget(self.btn_bat_full)
        self.card_battery.body.addLayout(bat_row)
        root.addWidget(self.card_battery)

        # Footer
        footer = QtWidgets.QHBoxLayout()
        footer.setContentsMargins(4, 2, 4, 0)
        self.check_startup = QtWidgets.QCheckBox(self.t.tr("run_on_startup"))
        self.check_startup.setChecked(self.cb["is_autostart"]())
        self.check_startup.toggled.connect(self.cb["set_autostart"])

        self.btn_quit = QtWidgets.QPushButton(self.t.tr("quit"))
        self.btn_quit.setObjectName("SecondaryButton")
        self.btn_quit.clicked.connect(self.cb["quit_app"])

        footer.addWidget(self.check_startup)
        footer.addStretch(1)
        footer.addWidget(self.btn_quit)
        root.addLayout(footer)

    def apply_theme(self) -> None:
        dark = self.config.get_string("ui_mode", "dark") != "light"
        self.palette = get_palette(dark)
        self.setStyleSheet(build_stylesheet(self.palette))

        fg = self.palette.fore_main
        self.card_perf.set_icon(make_section_icon("cpu", fg))
        self.card_gpu.set_icon(make_section_icon("gpu", fg))
        self.card_screen.set_icon(make_section_icon("screen", fg))
        self.card_kbd.set_icon(make_section_icon("keyboard", fg))
        self.card_battery.set_icon(make_section_icon("battery", fg))

        for btn in self._all_mode_buttons:
            btn.set_theme(self.palette)
        self._update_color_swatch(self.config.get_string("aura_color", "#ffffff"))

    def retranslate(self) -> None:
        self.card_perf.set_title(self.t.tr("performance_mode"))
        self.btn_silent.setText(self.t.tr("silent"))
        self.btn_balanced.setText(self.t.tr("balanced"))
        self.btn_turbo.setText(self.t.tr("turbo"))
        self.btn_fans.setText(self.t.tr("fans_power"))

        self.card_gpu.set_title(self.t.tr("gpu_mode"))
        self.btn_eco.setText(self.t.tr("eco"))
        self.btn_standard.setText(self.t.tr("standard"))
        self.btn_ultimate.setText(self.t.tr("ultimate"))
        self.btn_optimized.setText(self.t.tr("optimized"))
        self.btn_kill_gpu.setText(self.t.tr("stop_gpu_apps"))
        self.lbl_gpu_tip.setText(self.t.tr("auto_gpu_tip"))

        self.card_screen.set_title(self.t.tr("laptop_screen"))
        self.btn_screen_auto.setText(self.t.tr("auto_mode"))
        self.btn_overdrive.setText(self.t.tr("overdrive"))

        self.card_kbd.set_title(self.t.tr("keyboard"))
        self.btn_kbd_color.setText(self.t.tr("color"))
        self.btn_fn_lock.setText(self.t.tr("fn_lock"))
        self.btn_extra.setText(self.t.tr("extra"))

        self.card_battery.set_title(self.t.tr("battery_limit"))
        self.check_startup.setText(self.t.tr("run_on_startup"))
        self.btn_quit.setText(self.t.tr("quit"))

    def update_modes_ui(
        self,
        perf_mode: int,
        gpu_mode: int,
        optimized_gpu: bool,
        eco_supported: bool,
        mux_supported: bool,
        screen_auto: bool,
        current_hz: int | None,
        max_hz: int,
        overdrive: bool,
        overdrive_supported: bool,
        fn_lock: bool,
        fn_lock_supported: bool,
        hardware_ready: bool,
    ) -> None:
        self.lbl_notice.setVisible(not hardware_ready)
        if not hardware_ready:
            self.lbl_notice.setText(self.t.tr("backend_unavailable"))

        self.btn_silent.set_activated(perf_mode == 2)
        self.btn_balanced.set_activated(perf_mode == 0)
        self.btn_turbo.set_activated(perf_mode == 1)

        self.btn_eco.setEnabled(eco_supported)
        self.btn_optimized.setEnabled(eco_supported)
        self.btn_ultimate.setEnabled(mux_supported)

        self.btn_eco.set_activated((not optimized_gpu) and gpu_mode == 0)
        self.btn_standard.set_activated((not optimized_gpu) and gpu_mode == 1)
        self.btn_ultimate.set_activated(gpu_mode == 2)
        self.btn_optimized.set_activated(optimized_gpu)
        self.lbl_gpu_tip.setVisible(optimized_gpu)

        self.btn_maxhz.setText(f"{max_hz}Hz")
        self.btn_screen_auto.set_activated(screen_auto)
        self.btn_60hz.set_activated((not screen_auto) and current_hz == 60)
        self.btn_maxhz.set_activated((not screen_auto) and current_hz == max_hz)
        if current_hz:
            self.card_screen.set_telemetry(f"{current_hz}Hz")

        self.btn_overdrive.setEnabled(overdrive_supported)
        self.btn_overdrive.set_activated(overdrive)

        self.btn_fn_lock.setEnabled(fn_lock_supported)
        self.btn_fn_lock.set_activated(fn_lock)

    def update_telemetry(self, snap: SensorSnapshot) -> None:
        cpu_parts = []
        if snap.cpu_temp_c is not None:
            cpu_parts.append(f"{snap.cpu_temp_c:.0f}°C")
        if snap.cpu_fan_rpm is not None:
            cpu_parts.append(f"{snap.cpu_fan_rpm} RPM")
        self.card_perf.set_telemetry("  ".join(cpu_parts))

        gpu_parts = []
        if snap.gpu_temp_c is not None:
            gpu_parts.append(f"{snap.gpu_temp_c:.0f}°C")
        if snap.gpu_fan_rpm is not None:
            gpu_parts.append(f"{snap.gpu_fan_rpm} RPM")
        self.card_gpu.set_telemetry("  ".join(gpu_parts))

        bat_parts = []
        if snap.battery_percent is not None:
            bat_parts.append(f"{snap.battery_percent}%")
        if snap.battery_watts is not None:
            sign = "+" if snap.battery_watts > 0 else ""
            bat_parts.append(f"{sign}{snap.battery_watts:.1f}W")
        if snap.ac_online is True:
            bat_parts.append(self.t.tr("plugged_in"))
        elif snap.ac_online is False:
            bat_parts.append(self.t.tr("on_battery"))
        self.card_battery.set_telemetry("  ".join(bat_parts))

    def _on_aura_changed(self) -> None:
        mode = self.combo_aura.currentData()
        if mode:
            self.cb["set_aura"](str(mode), self.config.get_string("aura_color", "#ffffff"))

    def _on_pick_color(self) -> None:
        initial = QtGui.QColor(self.config.get_string("aura_color", "#ffffff"))
        chosen = QtWidgets.QColorDialog.getColor(initial, self, self.t.tr("color"))
        if chosen.isValid():
            hex_col = chosen.name()
            self.config.set("aura_color", hex_col)
            self._update_color_swatch(hex_col)
            mode = str(self.combo_aura.currentData() or "static")
            self.cb["set_aura"](mode, hex_col)

    def _update_color_swatch(self, hex_col: str) -> None:
        self.btn_kbd_color.setStyleSheet(
            f"border-left: 6px solid {hex_col}; padding-left: 8px;"
        )

    def _on_battery_slider_moved(self, val: int) -> None:
        self.lbl_bat_limit.setText(f"{val}%")

    def _on_battery_slider_committed(self) -> None:
        self._set_battery_limit(self.slider_battery.value())

    def _set_battery_limit(self, val: int) -> None:
        self.slider_battery.blockSignals(True)
        self.slider_battery.setValue(val)
        self.slider_battery.blockSignals(False)
        self.lbl_bat_limit.setText(f"{val}%")
        self.cb["set_battery_limit"](val)

    def position_near_tray(self) -> None:
        screen = QtGui.QGuiApplication.primaryScreen()
        if not screen:
            return
        avail = screen.availableGeometry()
        self.adjustSize()
        x = avail.right() - self.width() - 14
        y = avail.bottom() - self.height() - 14
        self.move(max(avail.left(), x), max(avail.top(), y))

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        # Minimize to system tray instead of quitting, matching G-Helper
        event.ignore()
        self.hide()
