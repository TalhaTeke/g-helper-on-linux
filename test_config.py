"""Tests for AppConfig persistence and recovery."""

import tempfile
import unittest
from pathlib import Path

from ghelper_linux.config import AppConfig


class TestAppConfig(unittest.TestCase):
    def test_defaults_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = AppConfig(cfg_path)
            self.assertEqual(cfg.get_int("charge_limit"), 80)

            cfg.set("charge_limit", 75)
            cfg.set_fan_curve(1, "CPU", [(30, 10), (90, 95)])

            reloaded = AppConfig(cfg_path)
            self.assertEqual(reloaded.get_int("charge_limit"), 75)
            self.assertEqual(reloaded.get_fan_curve(1, "CPU"), [(30, 10), (90, 95)])

    def test_corrupt_json_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text('{"charge_limit": 65, "ui_mode": "light", BROKEN', encoding="utf-8")
            cfg = AppConfig(cfg_path)
            self.assertEqual(cfg.get_int("charge_limit"), 65)
            self.assertEqual(cfg.get_string("ui_mode"), "light")


if __name__ == "__main__":
    unittest.main()
