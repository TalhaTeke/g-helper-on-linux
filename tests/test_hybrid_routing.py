"""Tests for hybrid D-Bus (asusd/supergfxctl) routing when daemons are active."""

import unittest
from unittest.mock import patch

from ghelper_linux.backends.dbus_clients import AsusdClient, SupergfxClient
from ghelper_linux.backends.gpu import GPU_ECO, GPU_ULTIMATE, GpuBackend
from ghelper_linux.backends.performance import PerformanceBackend
from ghelper_linux.backends.sysfs import SysfsHelper


class TestHybridRouting(unittest.TestCase):
    def test_asusd_preferred_when_available(self):
        calls = []

        def fake_runner(cmd):
            calls.append(cmd)
            if cmd[:2] == ["asusctl", "--version"]:
                return 0, "asusctl 6.0.12", ""
            if cmd[:2] == ["busctl", "list"]:
                return 0, "xyz.ljones.Asusd 123 asusd root", ""
            if cmd[:3] == ["asusctl", "profile", "-p"]:
                return 0, "Active profile is Performance", ""
            if cmd[:3] == ["asusctl", "profile", "-P"]:
                return 0, "", ""
            return 0, "", ""

        with patch("shutil.which", return_value="/usr/bin/asusctl"):
            asusd = AsusdClient(runner=fake_runner)
            perf = PerformanceBackend(sysfs=SysfsHelper("/nonexistent"), asusd=asusd, runner=fake_runner)
            self.assertEqual(perf.get_mode(), 1)
            ok, src = perf.set_mode(2)
            self.assertTrue(ok)
            self.assertEqual(src, "asusd")
            self.assertIn(["asusctl", "profile", "-P", "Quiet"], calls)

    def test_supergfx_preferred_when_available(self):
        calls = []

        def fake_runner(cmd):
            calls.append(cmd)
            if cmd == ["supergfxctl", "-g"]:
                return 0, "Integrated", ""
            if cmd[:2] == ["supergfxctl", "-m"]:
                return 0, "Reboot required", ""
            return 0, "", ""

        with patch("shutil.which", return_value="/usr/bin/supergfxctl"):
            sgfx = SupergfxClient(runner=fake_runner)
            gpu = GpuBackend(sysfs=SysfsHelper("/nonexistent"), supergfx=sgfx, runner=fake_runner)
            self.assertEqual(gpu.get_mode(), GPU_ECO)
            ok, reboot, src = gpu.set_mode(GPU_ULTIMATE)
            self.assertTrue(ok)
            self.assertTrue(reboot)
            self.assertEqual(src, "supergfxctl")
            self.assertIn(["supergfxctl", "-m", "AsusMuxDgpu"], calls)


if __name__ == "__main__":
    unittest.main()
