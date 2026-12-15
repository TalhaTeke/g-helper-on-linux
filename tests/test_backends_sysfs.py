"""Tests for direct Linux sysfs backends using a temporary fake sysfs tree."""

import tempfile
import unittest
from pathlib import Path

from ghelper_linux.backends.battery import BatteryBackend
from ghelper_linux.backends.dbus_clients import AsusdClient, SupergfxClient
from ghelper_linux.backends.display import DisplayBackend
from ghelper_linux.backends.gpu import GPU_ECO, GPU_STANDARD, GPU_ULTIMATE, GpuBackend
from ghelper_linux.backends.keyboard import KeyboardBackend
from ghelper_linux.backends.performance import PerformanceBackend
from ghelper_linux.backends.sensors import SensorsBackend
from ghelper_linux.backends.sysfs import SysfsHelper


def _disabled_runner(_cmd):
    return 1, "", "disabled"


class TestSysfsBackends(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sysfs = SysfsHelper(self.root)
        self.no_asusd = AsusdClient(runner=_disabled_runner)
        self.no_supergfx = SupergfxClient(runner=_disabled_runner)

    def tearDown(self):
        self.tmp.cleanup()

    def _mk(self, rel: str, content: str) -> Path:
        p = self.root / rel.lstrip("/")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def test_sysfs_path_idempotent(self):
        first = self.sysfs.path("/sys/devices/platform/asus-nb-wmi")
        second = self.sysfs.path(first)
        self.assertEqual(first, second)

    def test_performance_mode_and_fan_curve_sysfs(self):
        self._mk("sys/devices/platform/asus-nb-wmi/throttle_thermal_policy", "0\n")
        self._mk("sys/class/hwmon/hwmon3/name", "asus_custom_fan_curve\n")
        self._mk("sys/class/hwmon/hwmon3/pwm1_enable", "2\n")
        for i in range(1, 9):
            self._mk(f"sys/class/hwmon/hwmon3/pwm1_auto_point{i}_temp", "40\n")
            self._mk(f"sys/class/hwmon/hwmon3/pwm1_auto_point{i}_pwm", "50\n")

        perf = PerformanceBackend(sysfs=self.sysfs, asusd=self.no_asusd, runner=_disabled_runner)
        self.assertTrue(perf.is_supported())
        self.assertEqual(perf.get_mode(), 0)

        ok, src = perf.set_mode(1)
        self.assertTrue(ok)
        self.assertEqual(src, "sysfs")
        self.assertEqual(perf.get_mode(), 1)

        ok_fc, _ = perf.apply_fan_curve(1, "CPU", [(30, 0), (50, 40), (80, 100)])
        self.assertTrue(ok_fc)
        self.assertEqual(self.sysfs.read_int("sys/class/hwmon/hwmon3/pwm1_enable"), 1)
        self.assertEqual(self.sysfs.read_int("sys/class/hwmon/hwmon3/pwm1_auto_point1_temp"), 30)
        self.assertEqual(self.sysfs.read_int("sys/class/hwmon/hwmon3/pwm1_auto_point8_pwm"), 255)

    def test_gpu_eco_standard_ultimate_sysfs(self):
        self._mk("sys/devices/platform/asus-nb-wmi/dgpu_disable", "0\n")
        self._mk("sys/devices/platform/asus-nb-wmi/gpu_mux_mode", "1\n")

        gpu = GpuBackend(sysfs=self.sysfs, supergfx=self.no_supergfx, runner=_disabled_runner)
        self.assertTrue(gpu.supports_eco())
        self.assertTrue(gpu.supports_mux())
        self.assertEqual(gpu.get_mode(), GPU_STANDARD)

        ok, reboot, _ = gpu.set_mode(GPU_ECO)
        self.assertTrue(ok)
        self.assertFalse(reboot)
        self.assertEqual(gpu.get_mode(), GPU_ECO)

        ok, reboot, _ = gpu.set_mode(GPU_ULTIMATE)
        self.assertTrue(ok)
        self.assertTrue(reboot)
        self.assertEqual(gpu.get_mode(), GPU_ULTIMATE)

    def test_battery_and_sensors(self):
        self._mk("sys/class/power_supply/AC0/type", "Mains\n")
        self._mk("sys/class/power_supply/AC0/online", "0\n")
        self._mk("sys/class/power_supply/BAT0/capacity", "72\n")
        self._mk("sys/class/power_supply/BAT0/status", "Discharging\n")
        self._mk("sys/class/power_supply/BAT0/power_now", "14500000\n")
        self._mk("sys/class/power_supply/BAT0/charge_control_end_threshold", "80\n")

        self._mk("sys/class/hwmon/hwmon0/name", "k10temp\n")
        self._mk("sys/class/hwmon/hwmon0/temp1_input", "54200\n")
        self._mk("sys/class/hwmon/hwmon0/temp1_label", "Tctl\n")
        self._mk("sys/class/hwmon/hwmon1/name", "asus\n")
        self._mk("sys/class/hwmon/hwmon1/fan1_input", "2350\n")
        self._mk("sys/class/hwmon/hwmon1/fan1_label", "cpu_fan\n")

        bat = BatteryBackend(sysfs=self.sysfs, asusd=self.no_asusd)
        self.assertTrue(bat.is_supported())
        self.assertEqual(bat.get_charge_limit(), 80)
        ok, _ = bat.set_charge_limit(65)
        self.assertTrue(ok)
        self.assertEqual(bat.get_charge_limit(), 65)

        snap = SensorsBackend(sysfs=self.sysfs).read_snapshot()
        self.assertEqual(snap.cpu_temp_c, 54.2)
        self.assertEqual(snap.cpu_fan_rpm, 2350)
        self.assertEqual(snap.battery_percent, 72)
        self.assertEqual(snap.battery_watts, -14.5)
        self.assertFalse(snap.ac_online)

    def test_keyboard_and_display_sysfs(self):
        # Use ':'-free name on Windows host while exercising real globbing (*kbd_backlight*)
        self._mk("sys/class/leds/asus_kbd_backlight/brightness", "1\n")
        self._mk("sys/class/leds/asus_kbd_backlight/max_brightness", "3\n")
        self._mk("sys/class/leds/asus_kbd_backlight/kbd_rgb_mode", "1 0 255 255 255 1\n")
        self._mk("sys/devices/platform/asus-nb-wmi/fn_lock", "0\n")
        self._mk("sys/devices/platform/asus-nb-wmi/panel_od", "0\n")

        kbd = KeyboardBackend(sysfs=self.sysfs, asusd=self.no_asusd)
        self.assertTrue(kbd.set_brightness(3)[0])
        self.assertEqual(kbd.get_brightness(), 3)
        self.assertTrue(kbd.set_aura("breathe", "#ff2020", 2)[0])
        self.assertEqual(
            self.sysfs.read_text("sys/class/leds/asus_kbd_backlight/kbd_rgb_mode"),
            "1 1 255 32 32 2",
        )
        self.assertTrue(kbd.set_fn_lock(True)[0])
        self.assertTrue(kbd.get_fn_lock())

        disp = DisplayBackend(sysfs=self.sysfs, runner=_disabled_runner)
        self.assertTrue(disp.set_overdrive(True)[0])
        self.assertTrue(disp.get_overdrive())


if __name__ == "__main__":
    unittest.main()
