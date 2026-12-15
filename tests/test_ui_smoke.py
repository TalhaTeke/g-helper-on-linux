"""Offscreen Qt6 smoke tests for MainWindow, FansDialog, and ExtraDialog."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from ghelper_linux.backends import (
    BatteryBackend,
    DisplayBackend,
    GpuBackend,
    KeyboardBackend,
    PerformanceBackend,
)
from ghelper_linux.backends.sensors import SensorSnapshot
from ghelper_linux.backends.sysfs import SysfsHelper
from ghelper_linux.config import AppConfig
from ghelper_linux.i18n import Translator
from ghelper_linux.ui.extra_dialog import ExtraDialog
from ghelper_linux.ui.fans_dialog import FansDialog
from ghelper_linux.ui.icons import make_tray_icon
from ghelper_linux.ui.main_window import MainWindow
from ghelper_linux.ui.qt import QtWidgets


class TestUiSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_windows_render_and_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = AppConfig(Path(tmp) / "config.json")
            t = Translator("tr")
            noop = lambda *a, **kw: None
            callbacks = {
                "set_perf_mode": noop,
                "set_gpu_mode": noop,
                "kill_gpu_apps": noop,
                "open_fans": noop,
                "open_extra": noop,
                "toggle_screen_auto": noop,
                "set_refresh": noop,
                "set_max_refresh": noop,
                "toggle_overdrive": noop,
                "set_aura": noop,
                "toggle_fn_lock": noop,
                "set_battery_limit": noop,
                "is_autostart": lambda: False,
                "set_autostart": noop,
                "toggle_window": noop,
                "quit_app": noop,
            }
            win = MainWindow(cfg, t, "ASUS ROG Zephyrus G14", callbacks)
            win.update_modes_ui(
                perf_mode=1,
                gpu_mode=0,
                optimized_gpu=False,
                eco_supported=True,
                mux_supported=True,
                screen_auto=False,
                current_hz=165,
                max_hz=165,
                overdrive=True,
                overdrive_supported=True,
                fn_lock=False,
                fn_lock_supported=True,
                hardware_ready=True,
            )
            win.update_telemetry(
                SensorSnapshot(
                    cpu_temp_c=52.0,
                    gpu_temp_c=44.0,
                    cpu_fan_rpm=2200,
                    gpu_fan_rpm=2100,
                    battery_percent=80,
                    battery_watts=-11.2,
                    ac_online=False,
                )
            )
            self.assertTrue(win.btn_turbo.is_activated())
            self.assertTrue(win.btn_eco.is_activated())
            self.assertIn("52°C", win.card_perf.telemetry_label.text())

            sysfs = SysfsHelper(Path(tmp))
            perf = PerformanceBackend(sysfs=sysfs, runner=lambda _: (1, "", ""))
            fans = FansDialog(cfg, t, perf, win.palette)
            fans.load_mode(1)
            self.assertEqual(len(fans.chart_cpu.points()), 8)
            self.assertFalse(fans.chart_cpu.grab().isNull())
            self.assertFalse(make_tray_icon(0).isNull())

            extra = ExtraDialog(
                cfg,
                t,
                perf,
                GpuBackend(sysfs=sysfs, runner=lambda _: (1, "", "")),
                DisplayBackend(sysfs=sysfs, runner=lambda _: (1, "", "")),
                KeyboardBackend(sysfs=sysfs),
                BatteryBackend(sysfs=sysfs),
                win.palette,
            )
            self.assertIn("asusd", extra.diag_text.toPlainText())


if __name__ == "__main__":
    unittest.main()
