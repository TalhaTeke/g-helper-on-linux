"""Performance mode, fan curve, power limit, and CPU boost backend for Linux."""

from __future__ import annotations

import shutil
from pathlib import Path

from .dbus_clients import AsusdClient
from .sysfs import SysfsHelper, is_command_available, run_cmd


DEFAULT_CURVES: dict[int, dict[str, list[tuple[int, int]]]] = {
    0: {  # Balanced
        "CPU": [(30, 0), (45, 10), (55, 25), (65, 40), (75, 55), (85, 75), (92, 90), (98, 100)],
        "GPU": [(30, 0), (45, 10), (55, 25), (65, 42), (75, 60), (83, 80), (88, 95), (95, 100)],
        "Mid": [(30, 0), (45, 10), (55, 20), (65, 35), (75, 50), (85, 70), (92, 85), (98, 100)],
    },
    1: {  # Turbo
        "CPU": [(30, 15), (45, 28), (55, 42), (65, 58), (75, 75), (85, 90), (92, 100), (98, 100)],
        "GPU": [(30, 15), (45, 30), (55, 45), (65, 62), (75, 80), (82, 95), (88, 100), (95, 100)],
        "Mid": [(30, 10), (45, 22), (55, 35), (65, 50), (75, 70), (85, 85), (92, 100), (98, 100)],
    },
    2: {  # Silent
        "CPU": [(30, 0), (50, 0), (60, 12), (70, 22), (80, 35), (88, 50), (94, 70), (98, 85)],
        "GPU": [(30, 0), (50, 0), (60, 12), (70, 24), (80, 38), (86, 55), (92, 75), (96, 90)],
        "Mid": [(30, 0), (50, 0), (60, 10), (70, 20), (80, 32), (88, 45), (94, 65), (98, 80)],
    },
}


class PerformanceBackend:
    """Controls ASUS thermal policy, fan curves, CPU power limits, and OS power profiles."""

    THROTTLE_PATHS = [
        "/sys/class/firmware-attributes/asus-armoury/attributes/throttle_thermal_policy/current_value",
        "/sys/devices/platform/asus-nb-wmi/throttle_thermal_policy",
    ]
    PLATFORM_PROFILE_PATH = "/sys/firmware/acpi/platform_profile"

    def __init__(
        self,
        sysfs: SysfsHelper | None = None,
        asusd: AsusdClient | None = None,
        runner=None,
    ) -> None:
        self.sysfs = sysfs or SysfsHelper()
        self.asusd = asusd or AsusdClient(runner=runner)
        self._run = runner or (lambda cmd: run_cmd(cmd, timeout=4.0))

    def is_supported(self) -> bool:
        return (
            self.sysfs.find_first(self.THROTTLE_PATHS) is not None
            or self.sysfs.exists(self.PLATFORM_PROFILE_PATH)
            or self.asusd.is_available()
        )

    def get_mode(self) -> int:
        if self.asusd.is_available():
            m = self.asusd.get_profile()
            if m is not None:
                return m

        p = self.sysfs.find_first(self.THROTTLE_PATHS)
        if p is not None:
            val = self.sysfs.read_int(p)
            if val in (0, 1, 2):
                return val

        prof = (self.sysfs.read_text(self.PLATFORM_PROFILE_PATH, "") or "").lower()
        if prof == "performance":
            return 1
        if prof in ("low-power", "quiet"):
            return 2
        return 0

    def set_mode(self, mode: int) -> tuple[bool, str]:
        mode = mode if mode in (0, 1, 2) else 0
        if self.asusd.is_available() and self.asusd.set_profile(mode):
            return True, "asusd"

        p = self.sysfs.find_first(self.THROTTLE_PATHS)
        if p is not None:
            ok, src = self.sysfs.write_text(p, mode)
            if ok:
                return True, src

        if self.sysfs.exists(self.PLATFORM_PROFILE_PATH):
            prof = {0: "balanced", 1: "performance", 2: "low-power"}[mode]
            ok, src = self.sysfs.write_text(self.PLATFORM_PROFILE_PATH, prof)
            if ok:
                return True, src

        return False, "No ASUS thermal policy backend available"

    def set_os_power_profile(self, profile: str) -> bool:
        """Sets power-profiles-daemon profile: power-saver | balanced | performance."""
        if not is_command_available("powerprofilesctl"):
            return False
        rc, _, _ = self._run(["powerprofilesctl", "set", profile])
        return rc == 0

    def get_os_power_profile(self) -> str | None:
        if not is_command_available("powerprofilesctl"):
            return None
        rc, out, _ = self._run(["powerprofilesctl", "get"])
        return out.strip() if rc == 0 and out else None

    def _find_fan_curve_hwmon(self) -> Path | None:
        for hwmon in self.sysfs.glob("/sys/class/hwmon/hwmon*"):
            name = (self.sysfs.read_text(hwmon / "name", "") or "").lower()
            if "fan_curve" in name or (hwmon / "pwm1_auto_point1_temp").exists():
                return hwmon
        return None

    def supports_fan_curves(self) -> bool:
        return self._find_fan_curve_hwmon() is not None or self.asusd.is_available()

    def apply_fan_curve(self, mode: int, fan: str, points: list[tuple[int, int]]) -> tuple[bool, str]:
        sanitized = self._sanitize_curve(points)
        if self.asusd.is_available() and self.asusd.set_fan_curve(mode, fan, sanitized):
            return True, "asusd"

        hwmon = self._find_fan_curve_hwmon()
        if hwmon is None:
            return False, "No fan curve hwmon interface"

        pwm_idx = {"CPU": 1, "GPU": 2, "MID": 3}.get(fan.upper(), 1)
        enable_path = hwmon / f"pwm{pwm_idx}_enable"
        if not enable_path.exists():
            return False, f"Fan channel pwm{pwm_idx} not present"

        for idx, (temp, pct) in enumerate(sanitized[:8], start=1):
            t_path = hwmon / f"pwm{pwm_idx}_auto_point{idx}_temp"
            p_path = hwmon / f"pwm{pwm_idx}_auto_point{idx}_pwm"
            if t_path.exists():
                self.sysfs.write_text(t_path, temp)
            if p_path.exists():
                pwm_val = max(0, min(255, round(pct * 255 / 100)))
                self.sysfs.write_text(p_path, pwm_val)

        ok, src = self.sysfs.write_text(enable_path, 1)
        return ok, src

    def reset_fan_curves(self, mode: int) -> tuple[bool, str]:
        if self.asusd.is_available() and self.asusd.disable_fan_curve(mode):
            return True, "asusd"
        hwmon = self._find_fan_curve_hwmon()
        if hwmon is None:
            return False, "No fan curve hwmon interface"
        ok_any = False
        for idx in (1, 2, 3):
            en = hwmon / f"pwm{idx}_enable"
            if en.exists():
                ok, _ = self.sysfs.write_text(en, 2)
                ok_any = ok_any or ok
        return ok_any, "sysfs"

    @staticmethod
    def _sanitize_curve(points: list[tuple[int, int]]) -> list[tuple[int, int]]:
        pts = sorted((max(20, min(105, int(t))), max(0, min(100, int(p)))) for t, p in points[:8])
        while len(pts) < 8:
            pts.append(pts[-1] if pts else (90, 100))
        # Ensure non-decreasing PWM percentages and strictly/monotonically ordered temps
        for i in range(1, len(pts)):
            prev_t, prev_p = pts[i - 1]
            cur_t, cur_p = pts[i]
            pts[i] = (max(prev_t + 1, cur_t), max(prev_p, cur_p))
        return pts

    def supports_power_limits(self) -> bool:
        armoury = self.sysfs.path("/sys/class/firmware-attributes/asus-armoury/attributes")
        if armoury.exists() and (armoury / "ppt_pl1_spl").exists():
            return True
        return shutil.which("ryzenadj") is not None

    def get_power_limit_bounds(self, attr: str) -> tuple[int, int, int]:
        """Returns (min_w, max_w, current_w) for asus-armoury ppt_* attribute."""
        base = self.sysfs.path(f"/sys/class/firmware-attributes/asus-armoury/attributes/{attr}")
        min_v = self.sysfs.read_int(base / "min_value", 5) or 5
        max_v = self.sysfs.read_int(base / "max_value", 150) or 150
        cur_v = self.sysfs.read_int(base / "current_value", 45) or 45
        return min_v, max_v, cur_v

    def set_power_limits(self, pl1_w: int, pl2_w: int, fppt_w: int | None = None) -> tuple[bool, str]:
        armoury = self.sysfs.path("/sys/class/firmware-attributes/asus-armoury/attributes")
        wrote = False
        for attr, val in (("ppt_pl1_spl", pl1_w), ("ppt_pl2_sppt", pl2_w), ("ppt_fppt", fppt_w)):
            if val is None:
                continue
            target = armoury / attr / "current_value"
            if target.exists():
                ok, _ = self.sysfs.write_text(target, int(val))
                wrote = wrote or ok
        if wrote:
            return True, "asus-armoury"

        if shutil.which("ryzenadj"):
            cmd = ["ryzenadj", f"--stapm-limit={pl1_w * 1000}", f"--slow-limit={pl2_w * 1000}"]
            if fppt_w is not None:
                cmd.append(f"--fast-limit={fppt_w * 1000}")
            rc, _, err = self._run(cmd)
            return rc == 0, "ryzenadj" if rc == 0 else err

        return False, "No power limit interface available"

    def get_cpu_boost(self) -> bool | None:
        amd_boost = self.sysfs.path("/sys/devices/system/cpu/cpufreq/boost")
        if amd_boost.exists():
            val = self.sysfs.read_int(amd_boost)
            return bool(val) if val is not None else None
        intel_no_turbo = self.sysfs.path("/sys/devices/system/cpu/intel_pstate/no_turbo")
        if intel_no_turbo.exists():
            val = self.sysfs.read_int(intel_no_turbo)
            return (val == 0) if val is not None else None
        return None

    def set_cpu_boost(self, enabled: bool) -> tuple[bool, str]:
        amd_boost = self.sysfs.path("/sys/devices/system/cpu/cpufreq/boost")
        if amd_boost.exists():
            return self.sysfs.write_text(amd_boost, 1 if enabled else 0)
        intel_no_turbo = self.sysfs.path("/sys/devices/system/cpu/intel_pstate/no_turbo")
        if intel_no_turbo.exists():
            return self.sysfs.write_text(intel_no_turbo, 0 if enabled else 1)
        return False, "CPU boost sysfs node not found"
