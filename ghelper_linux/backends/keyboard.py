"""Keyboard backlight, Aura RGB modes, and Fn-Lock backend."""

from __future__ import annotations

from pathlib import Path

from .dbus_clients import AsusdClient
from .sysfs import SysfsHelper


AURA_MODES = [
    ("static", 0),
    ("breathe", 1),
    ("cycle", 2),
    ("rainbow", 3),
    ("strobe", 10),
]


class KeyboardBackend:
    """Controls ASUS laptop keyboard brightness, Aura RGB, and Fn-Lock."""

    KBD_LED_DIR = "/sys/class/leds/asus::kbd_backlight"
    FN_LOCK_PATHS = [
        "/sys/class/firmware-attributes/asus-armoury/attributes/fn_lock/current_value",
        "/sys/devices/platform/asus-nb-wmi/fn_lock",
    ]

    def __init__(
        self,
        sysfs: SysfsHelper | None = None,
        asusd: AsusdClient | None = None,
        kbd_led_dir: str | None = None,
    ) -> None:
        self.sysfs = sysfs or SysfsHelper()
        self.asusd = asusd or AsusdClient()
        self._kbd_led_dir = kbd_led_dir

    def _led_dir(self) -> Path | None:
        if self._kbd_led_dir is not None:
            p = self.sysfs.path(self._kbd_led_dir)
            return p if p.exists() else None
        primary = self.sysfs.path(self.KBD_LED_DIR)
        if primary.exists():
            return primary
        for cand in self.sysfs.glob("/sys/class/leds/*kbd_backlight*"):
            if cand.is_dir():
                return cand
        return None

    def _led_path(self, name: str) -> Path:
        base = self._led_dir()
        if base is not None:
            return base / name
        return self.sysfs.path(f"{self.KBD_LED_DIR}/{name}")

    def supports_backlight(self) -> bool:
        return self._led_path("brightness").exists() or self.asusd.is_available()

    def get_brightness(self) -> int:
        p = self._led_path("brightness")
        if p.exists():
            return self.sysfs.read_int(p, 0) or 0
        return 0

    def get_max_brightness(self) -> int:
        p = self._led_path("max_brightness")
        if p.exists():
            return max(1, self.sysfs.read_int(p, 3) or 3)
        return 3

    def set_brightness(self, level: int) -> tuple[bool, str]:
        clamped = max(0, min(self.get_max_brightness(), int(level)))
        if self.asusd.is_available() and self.asusd.set_kbd_brightness(clamped):
            return True, "asusd"
        p = self._led_path("brightness")
        if p.exists():
            return self.sysfs.write_text(p, clamped)
        return False, "Keyboard backlight sysfs node not found"

    def supports_rgb(self) -> bool:
        return self._led_path("kbd_rgb_mode").exists() or self.asusd.is_available()

    def set_aura(self, mode_name: str, hex_color: str = "#ffffff", speed: int = 1) -> tuple[bool, str]:
        speed_str = {0: "low", 1: "med", 2: "high"}.get(speed, "med")
        if self.asusd.is_available() and self.asusd.set_aura_mode(mode_name, hex_color, speed_str):
            return True, "asusd"

        rgb_node = self._led_path("kbd_rgb_mode")
        if rgb_node.exists():
            clean = hex_color.lstrip("#")
            if len(clean) != 6:
                clean = "ffffff"
            r = int(clean[0:2], 16)
            g = int(clean[2:4], 16)
            b = int(clean[4:6], 16)
            mode_id = dict(AURA_MODES).get(mode_name, 0)
            return self.sysfs.write_text(rgb_node, f"1 {mode_id} {r} {g} {b} {max(0, min(2, speed))}")

        return False, "Keyboard RGB backend not found"

    def supports_fn_lock(self) -> bool:
        return self.sysfs.find_first(self.FN_LOCK_PATHS) is not None

    def get_fn_lock(self) -> bool:
        p = self.sysfs.find_first(self.FN_LOCK_PATHS)
        return (self.sysfs.read_int(p, 0) or 0) == 1 if p is not None else False

    def set_fn_lock(self, enabled: bool) -> tuple[bool, str]:
        p = self.sysfs.find_first(self.FN_LOCK_PATHS)
        if p is None:
            return False, "fn_lock not supported"
        return self.sysfs.write_text(p, 1 if enabled else 0)
