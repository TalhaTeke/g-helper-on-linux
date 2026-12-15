"""Display refresh rate, Overdrive (panel_od), and Mini-LED control on Linux."""

from __future__ import annotations

import os
import re

from .sysfs import SysfsHelper, is_command_available, run_cmd


class DisplayBackend:
    """Manages internal display refresh rate (X11/Wayland) and ASUS panel sysfs flags."""

    PANEL_OD_PATHS = [
        "/sys/class/firmware-attributes/asus-armoury/attributes/panel_od/current_value",
        "/sys/devices/platform/asus-nb-wmi/panel_od",
    ]
    MINILED_PATHS = [
        "/sys/class/firmware-attributes/asus-armoury/attributes/mini_led_mode/current_value",
        "/sys/devices/platform/asus-nb-wmi/mini_led_mode",
    ]

    def __init__(self, sysfs: SysfsHelper | None = None, runner=None) -> None:
        self.sysfs = sysfs or SysfsHelper()
        self._run = runner or (lambda cmd: run_cmd(cmd, timeout=4.0))

    def get_refresh_info(self) -> tuple[str | None, int | None, list[int]]:
        """Returns (output_name, current_hz, available_hz_sorted)."""
        if is_command_available("xrandr") and os.environ.get("DISPLAY"):
            info = self._parse_xrandr()
            if info[0] is not None:
                return info

        if is_command_available("wlr-randr"):
            info = self._parse_wlr_randr()
            if info[0] is not None:
                return info

        if is_command_available("kscreen-doctor"):
            info = self._parse_kscreen()
            if info[0] is not None:
                return info

        return None, None, []

    def _parse_xrandr(self) -> tuple[str | None, int | None, list[int]]:
        rc, out, _ = self._run(["xrandr", "--query"])
        if rc != 0 or not out:
            return None, None, []

        current_output: str | None = None
        current_hz: int | None = None
        rates: set[int] = set()
        active_res: str | None = None

        for line in out.splitlines():
            if " connected" in line:
                name = line.split()[0]
                if name.startswith(("eDP", "LVDS", "DSI")) or current_output is None:
                    current_output = name
                    rates.clear()
                    current_hz = None
                    active_res = None
                continue

            if current_output and line.startswith("   "):
                parts = line.split()
                if not parts:
                    continue
                res = parts[0]
                has_current = "*" in line
                if has_current:
                    active_res = res
                if active_res is None or res == active_res:
                    for token in parts[1:]:
                        cleaned = token.replace("*", "").replace("+", "")
                        try:
                            hz = round(float(cleaned))
                            if 30 <= hz <= 500:
                                rates.add(hz)
                                if "*" in token:
                                    current_hz = hz
                        except ValueError:
                            continue

        return current_output, current_hz, sorted(rates)

    def _parse_wlr_randr(self) -> tuple[str | None, int | None, list[int]]:
        rc, out, _ = self._run(["wlr-randr"])
        if rc != 0 or not out:
            return None, None, []

        current_output: str | None = None
        current_hz: int | None = None
        rates: set[int] = set()
        for line in out.splitlines():
            if not line.startswith(" "):
                name = line.split()[0]
                if name.startswith(("eDP", "LVDS", "DSI")) or current_output is None:
                    current_output = name
                    rates.clear()
            elif current_output and "Hz" in line:
                m = re.search(r"(\d+(?:\.\d+)?)\s*Hz", line)
                if m:
                    hz = round(float(m.group(1)))
                    rates.add(hz)
                    if "(current)" in line:
                        current_hz = hz
        return current_output, current_hz, sorted(rates)

    def _parse_kscreen(self) -> tuple[str | None, int | None, list[int]]:
        rc, out, _ = self._run(["kscreen-doctor", "-o"])
        if rc != 0 or not out:
            return None, None, []
        current_output: str | None = None
        current_hz: int | None = None
        rates: set[int] = set()
        for line in out.splitlines():
            m_out = re.search(r"Output:\s+\d+\s+(\S+)", line)
            if m_out:
                name = m_out.group(1)
                if name.startswith(("eDP", "LVDS")) or current_output is None:
                    current_output = name
                    rates.clear()
            elif current_output and "@" in line:
                for m_hz in re.finditer(r"@(\d+)(\*?)", line):
                    hz = int(m_hz.group(1))
                    rates.add(hz)
                    if m_hz.group(2) == "*":
                        current_hz = hz
        return current_output, current_hz, sorted(rates)

    def set_refresh_rate(self, target_hz: int) -> tuple[bool, str]:
        output, _, rates = self.get_refresh_info()
        if not output:
            return False, "No active display output detected"
        if rates and target_hz not in rates:
            # Choose closest supported refresh rate
            target_hz = min(rates, key=lambda r: abs(r - target_hz))

        if is_command_available("xrandr") and os.environ.get("DISPLAY"):
            rc, _, err = self._run(["xrandr", "--output", output, "--rate", str(target_hz)])
            if rc == 0:
                return True, "xrandr"
            return False, err or "xrandr failed"

        if is_command_available("wlr-randr"):
            rc, _, err = self._run(["wlr-randr", "--output", output, "--mode", f"@{target_hz}Hz"])
            return rc == 0, "wlr-randr" if rc == 0 else err

        return False, "No supported display switcher found"

    def supports_overdrive(self) -> bool:
        return self.sysfs.find_first(self.PANEL_OD_PATHS) is not None

    def get_overdrive(self) -> bool:
        p = self.sysfs.find_first(self.PANEL_OD_PATHS)
        return (self.sysfs.read_int(p, 0) or 0) == 1 if p is not None else False

    def set_overdrive(self, enabled: bool) -> tuple[bool, str]:
        p = self.sysfs.find_first(self.PANEL_OD_PATHS)
        if p is None:
            return False, "panel_od not supported"
        return self.sysfs.write_text(p, 1 if enabled else 0)

    def supports_miniled(self) -> bool:
        return self.sysfs.find_first(self.MINILED_PATHS) is not None

    def get_miniled(self) -> bool:
        p = self.sysfs.find_first(self.MINILED_PATHS)
        return (self.sysfs.read_int(p, 0) or 0) == 1 if p is not None else False

    def set_miniled(self, enabled: bool) -> tuple[bool, str]:
        p = self.sysfs.find_first(self.MINILED_PATHS)
        if p is None:
            return False, "mini_led_mode not supported"
        return self.sysfs.write_text(p, 1 if enabled else 0)
