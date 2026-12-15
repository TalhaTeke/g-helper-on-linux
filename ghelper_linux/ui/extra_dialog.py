"""Extra Settings & Hardware Diagnostics dialog matching G-Helper's Extra window."""

from __future__ import annotations

import shutil
from typing import Callable

from ..backends import (
    BatteryBackend,
    DisplayBackend,
    GpuBackend,
    KeyboardBackend,
    PerformanceBackend,
)
from ..config import AppConfig
from ..i18n import Translator
from .icons import make_section_icon
from .qt import QtCore, QtWidgets
from .theme import ThemePalette
from .widgets import SectionCard


class ExtraDialog(QtWidgets.QDialog):
    """Keyboard extras, Display flags, Theme/Language, and Linux backend diagnostics."""

    def __init__(
        self,
        config: AppConfig,
        translator: Translator,
        perf: PerformanceBackend,
        gpu: GpuBackend,
        display: DisplayBackend,
        kbd: KeyboardBackend,
        battery: BatteryBackend,
        palette: ThemePalette,
        on_prefs_changed: Callable[[], None] | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.t = translator
        self.perf = perf
        self.gpu = gpu
        self.display = display
        self.kbd = kbd
        self.battery = battery
        self.palette = palette
        self.on_prefs_changed = on_prefs_changed

        self.setWindowTitle(self.t.tr("extra_title"))
        self.setMinimumWidth(460)
        self._build_ui()
        self.refresh_state()

    def _build_ui(self) -> None:
        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        # Keyboard Extras
        self.card_kbd = SectionCard(
            self.t.tr("keyboard"),
            make_section_icon("keyboard", self.palette.fore_main),
        )
        bright_row = QtWidgets.QHBoxLayout()
        self.lbl_kbd_bright = QtWidgets.QLabel(self.t.tr("kbd_brightness"))
        self.slider_kbd = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.slider_kbd.setRange(0, self.kbd.get_max_brightness())
        self.lbl_kbd_val = QtWidgets.QLabel("1")
        self.lbl_kbd_val.setMinimumWidth(24)
        self.slider_kbd.valueChanged.connect(self._on_kbd_brightness_changed)
        bright_row.addWidget(self.lbl_kbd_bright)
        bright_row.addWidget(self.slider_kbd, 1)
        bright_row.addWidget(self.lbl_kbd_val)
        self.card_kbd.body.addLayout(bright_row)

        speed_row = QtWidgets.QHBoxLayout()
        self.lbl_speed = QtWidgets.QLabel(self.t.tr("kbd_speed"))
        self.combo_speed = QtWidgets.QComboBox()
        self.combo_speed.addItem(self.t.tr("aura_slow"), 0)
        self.combo_speed.addItem(self.t.tr("aura_normal"), 1)
        self.combo_speed.addItem(self.t.tr("aura_fast"), 2)
        self.combo_speed.currentIndexChanged.connect(self._on_speed_changed)
        speed_row.addWidget(self.lbl_speed)
        speed_row.addWidget(self.combo_speed, 1)
        self.card_kbd.body.addLayout(speed_row)

        self.check_fn_lock = QtWidgets.QCheckBox(self.t.tr("fn_lock"))
        self.check_fn_lock.toggled.connect(lambda c: self.kbd.set_fn_lock(c))
        self.card_kbd.body.addWidget(self.check_fn_lock)
        root.addWidget(self.card_kbd)

        # Display & App Preferences
        self.card_prefs = SectionCard(
            self.t.tr("settings"),
            make_section_icon("screen", self.palette.fore_main),
        )
        self.check_overdrive = QtWidgets.QCheckBox(self.t.tr("overdrive"))
        self.check_overdrive.toggled.connect(lambda c: self.display.set_overdrive(c))
        self.check_miniled = QtWidgets.QCheckBox(self.t.tr("miniled"))
        self.check_miniled.toggled.connect(lambda c: self.display.set_miniled(c))
        self.card_prefs.body.addWidget(self.check_overdrive)
        self.card_prefs.body.addWidget(self.check_miniled)

        theme_row = QtWidgets.QHBoxLayout()
        theme_row.addWidget(QtWidgets.QLabel(self.t.tr("theme")))
        self.combo_theme = QtWidgets.QComboBox()
        self.combo_theme.addItem(self.t.tr("theme_dark"), "dark")
        self.combo_theme.addItem(self.t.tr("theme_light"), "light")
        self.combo_theme.currentIndexChanged.connect(self._on_theme_changed)
        theme_row.addWidget(self.combo_theme, 1)
        self.card_prefs.body.addLayout(theme_row)

        lang_row = QtWidgets.QHBoxLayout()
        lang_row.addWidget(QtWidgets.QLabel(self.t.tr("language")))
        self.combo_lang = QtWidgets.QComboBox()
        self.combo_lang.addItem("English", "en")
        self.combo_lang.addItem("Türkçe", "tr")
        self.combo_lang.currentIndexChanged.connect(self._on_lang_changed)
        lang_row.addWidget(self.combo_lang, 1)
        self.card_prefs.body.addLayout(lang_row)
        root.addWidget(self.card_prefs)

        # Diagnostics Card
        self.card_diag = SectionCard(
            self.t.tr("diagnostics"),
            make_section_icon("cpu", self.palette.fore_main),
        )
        self.diag_text = QtWidgets.QPlainTextEdit()
        self.diag_text.setReadOnly(True)
        self.diag_text.setMaximumHeight(135)
        self.card_diag.body.addWidget(self.diag_text)
        root.addWidget(self.card_diag)

        close_row = QtWidgets.QHBoxLayout()
        close_row.addStretch(1)
        btn_close = QtWidgets.QPushButton(self.t.tr("close"))
        btn_close.clicked.connect(self.close)
        close_row.addWidget(btn_close)
        root.addLayout(close_row)

    def refresh_state(self) -> None:
        self.slider_kbd.blockSignals(True)
        b = self.kbd.get_brightness()
        self.slider_kbd.setValue(b)
        self.lbl_kbd_val.setText(str(b))
        self.slider_kbd.blockSignals(False)

        sp_idx = self.combo_speed.findData(self.config.get_int("aura_speed", 1))
        if sp_idx >= 0:
            self.combo_speed.blockSignals(True)
            self.combo_speed.setCurrentIndex(sp_idx)
            self.combo_speed.blockSignals(False)

        self.check_fn_lock.blockSignals(True)
        self.check_fn_lock.setEnabled(self.kbd.supports_fn_lock())
        self.check_fn_lock.setChecked(self.kbd.get_fn_lock())
        self.check_fn_lock.blockSignals(False)

        self.check_overdrive.blockSignals(True)
        self.check_overdrive.setEnabled(self.display.supports_overdrive())
        self.check_overdrive.setChecked(self.display.get_overdrive())
        self.check_overdrive.blockSignals(False)

        self.check_miniled.blockSignals(True)
        self.check_miniled.setEnabled(self.display.supports_miniled())
        self.check_miniled.setChecked(self.display.get_miniled())
        self.check_miniled.blockSignals(False)

        t_idx = self.combo_theme.findData(self.config.get_string("ui_mode", "dark"))
        if t_idx >= 0:
            self.combo_theme.blockSignals(True)
            self.combo_theme.setCurrentIndex(t_idx)
            self.combo_theme.blockSignals(False)

        l_idx = self.combo_lang.findData(self.t.lang)
        if l_idx >= 0:
            self.combo_lang.blockSignals(True)
            self.combo_lang.setCurrentIndex(l_idx)
            self.combo_lang.blockSignals(False)

        lines = [
            f"asusd (asusctl):        {'OK' if self.perf.asusd.is_available() else 'Not running'}",
            f"supergfxd (supergfxctl):{'OK' if self.gpu.supergfx.is_available() else 'Not running'}",
            f"ACPI/WMI Thermal:       {'OK' if self.perf.is_supported() else 'Unavailable'}",
            f"Fan Curves (hwmon/dbus):{'OK' if self.perf.supports_fan_curves() else 'Unavailable'}",
            f"Power Limits (armoury): {'OK' if self.perf.supports_power_limits() else 'Unavailable'}",
            f"GPU Eco / MUX:          Eco={'OK' if self.gpu.supports_eco() else 'No'}, MUX={'OK' if self.gpu.supports_mux() else 'No'}",
            f"Battery Limit sysfs:    {'OK' if self.battery.is_supported() else 'Unavailable'}",
            f"Keyboard Backlight/RGB: Backlight={'OK' if self.kbd.supports_backlight() else 'No'}, RGB={'OK' if self.kbd.supports_rgb() else 'No'}",
            f"powerprofilesctl:       {'OK' if shutil.which('powerprofilesctl') else 'Not installed'}",
        ]
        self.diag_text.setPlainText("\n".join(lines))

    def _on_kbd_brightness_changed(self, value: int) -> None:
        self.lbl_kbd_val.setText(str(value))
        self.config.set("keyboard_brightness", value)
        self.kbd.set_brightness(value)

    def _on_speed_changed(self) -> None:
        sp = self.combo_speed.currentData()
        if sp is not None:
            self.config.set("aura_speed", int(sp))
            if self.on_prefs_changed:
                self.on_prefs_changed()

    def _on_theme_changed(self) -> None:
        mode = self.combo_theme.currentData()
        if mode:
            self.config.set("ui_mode", str(mode))
            if self.on_prefs_changed:
                self.on_prefs_changed()

    def _on_lang_changed(self) -> None:
        lang = self.combo_lang.currentData()
        if lang:
            self.config.set("language", str(lang))
            self.t.set_language(str(lang))
            if self.on_prefs_changed:
                self.on_prefs_changed()
