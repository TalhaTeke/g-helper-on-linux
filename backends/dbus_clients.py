"""Hybrid D-Bus / CLI detection and wrappers for asusd (asusctl) and supergfxd (supergfxctl)."""

from __future__ import annotations

import shutil
from typing import Callable

from .sysfs import run_cmd


CommandRunner = Callable[[list[str]], tuple[int, str, str]]


class AsusdClient:
    """Interacts with asusctl / asusd (xyz.ljones.Asusd) when running on the system."""

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._run = runner or (lambda cmd: run_cmd(cmd, timeout=4.0))

    def is_available(self) -> bool:
        if not shutil.which("asusctl"):
            return False
        rc, _, _ = self._run(["asusctl", "--version"])
        if rc != 0:
            return False
        # Verify daemon responds on D-Bus (busctl / gdbus) if available
        if shutil.which("busctl"):
            rc_bus, out, _ = self._run(["busctl", "list", "--no-legend"])
            if rc_bus == 0:
                return ("xyz.ljones.Asusd" in out) or ("org.asuslinux.Daemon" in out)
        # Fallback probe via asusctl profile
        rc_p, _, _ = self._run(["asusctl", "profile", "-p"])
        return rc_p == 0

    def get_profile(self) -> int | None:
        """Returns 0=Balanced, 1=Turbo/Performance, 2=Silent/Quiet, or None."""
        rc, out, _ = self._run(["asusctl", "profile", "-p"])
        if rc != 0:
            return None
        low = out.lower()
        if "performance" in low or "turbo" in low:
            return 1
        if "quiet" in low or "silent" in low or "lowpower" in low:
            return 2
        if "balanced" in low:
            return 0
        return None

    def set_profile(self, mode: int) -> bool:
        name = {0: "Balanced", 1: "Performance", 2: "Quiet"}.get(mode, "Balanced")
        rc, _, _ = self._run(["asusctl", "profile", "-P", name])
        return rc == 0

    def set_fan_curve(self, mode: int, fan: str, points: list[tuple[int, int]]) -> bool:
        profile = {0: "Balanced", 1: "Performance", 2: "Quiet"}.get(mode, "Balanced")
        fan_name = fan.lower()  # cpu, gpu, mid
        curve_str = ",".join(f"{t}c:{p}%" for t, p in points[:8])
        rc, _, _ = self._run(
            ["asusctl", "fan-curve", "-m", profile, "-f", fan_name, "-D", curve_str, "-e", "true"]
        )
        return rc == 0

    def disable_fan_curve(self, mode: int) -> bool:
        profile = {0: "Balanced", 1: "Performance", 2: "Quiet"}.get(mode, "Balanced")
        rc, _, _ = self._run(["asusctl", "fan-curve", "-m", profile, "-e", "false"])
        return rc == 0

    def set_kbd_brightness(self, level: int) -> bool:
        level_name = {0: "off", 1: "low", 2: "med", 3: "high"}.get(max(0, min(3, level)), "low")
        rc, _, _ = self._run(["asusctl", "-k", level_name])
        return rc == 0

    def set_aura_mode(self, mode: str, hex_color: str = "ffffff", speed: str = "med") -> bool:
        clean_hex = hex_color.lstrip("#")
        if mode == "static":
            cmd = ["asusctl", "led-mode", "static", "-c", clean_hex]
        elif mode == "breathe":
            cmd = ["asusctl", "led-mode", "breathe", "-c", clean_hex, "-C", clean_hex, "-s", speed]
        elif mode == "rainbow":
            cmd = ["asusctl", "led-mode", "rainbow-cycle", "-s", speed]
        elif mode == "strobe":
            cmd = ["asusctl", "led-mode", "pulse", "-c", clean_hex, "-s", speed]
        else:
            cmd = ["asusctl", "led-mode", "static", "-c", clean_hex]
        rc, _, _ = self._run(cmd)
        return rc == 0

    def set_charge_limit(self, limit: int) -> bool:
        rc, _, _ = self._run(["asusctl", "-c", str(max(20, min(100, limit)))])
        return rc == 0


class SupergfxClient:
    """Interacts with supergfxctl / supergfxd (org.supergfxctl.Daemon)."""

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._run = runner or (lambda cmd: run_cmd(cmd, timeout=5.0))

    def is_available(self) -> bool:
        if not shutil.which("supergfxctl"):
            return False
        rc, _, _ = self._run(["supergfxctl", "-g"])
        return rc == 0

    def get_mode(self) -> str | None:
        rc, out, _ = self._run(["supergfxctl", "-g"])
        if rc != 0:
            return None
        return out.strip()

    def set_mode(self, mode_name: str) -> tuple[bool, str]:
        """mode_name: Integrated | Hybrid | AsusMuxDgpu | Vfkit."""
        rc, out, err = self._run(["supergfxctl", "-m", mode_name])
        return rc == 0, err or out
