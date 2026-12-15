"""Linux hwmon and power_supply sensor readers (CPU/GPU temp, Fan RPM, Battery)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .sysfs import SysfsHelper


@dataclass
class SensorSnapshot:
    cpu_temp_c: float | None = None
    gpu_temp_c: float | None = None
    cpu_fan_rpm: int | None = None
    gpu_fan_rpm: int | None = None
    mid_fan_rpm: int | None = None
    battery_percent: int | None = None
    battery_watts: float | None = None
    ac_online: bool | None = None
    battery_status: str = "Unknown"


class SensorsBackend:
    """Reads thermal, fan speed, and battery telemetry from Linux sysfs."""

    def __init__(self, sysfs: SysfsHelper | None = None) -> None:
        self.sysfs = sysfs or SysfsHelper()

    def read_snapshot(self) -> SensorSnapshot:
        snap = SensorSnapshot()
        cpu_temp, gpu_temp = self._read_temperatures()
        snap.cpu_temp_c = cpu_temp
        snap.gpu_temp_c = gpu_temp

        fans = self._read_fans()
        snap.cpu_fan_rpm = fans.get("cpu")
        snap.gpu_fan_rpm = fans.get("gpu")
        snap.mid_fan_rpm = fans.get("mid")

        cap, watts, ac, status = self._read_battery_info()
        snap.battery_percent = cap
        snap.battery_watts = watts
        snap.ac_online = ac
        snap.battery_status = status
        return snap

    def _hwmon_dirs(self) -> list[Path]:
        return self.sysfs.glob("/sys/class/hwmon/hwmon*")

    def _read_temperatures(self) -> tuple[float | None, float | None]:
        cpu_temp: float | None = None
        gpu_temp: float | None = None

        for hwmon in self._hwmon_dirs():
            name = (self.sysfs.read_text(hwmon / "name", "") or "").lower()
            for temp_file in sorted(hwmon.glob("temp*_input")):
                val = self.sysfs.read_int(temp_file)
                if val is None or val <= 0:
                    continue
                deg = round(val / 1000.0, 1)
                if deg > 130:
                    continue
                label_file = temp_file.with_name(temp_file.name.replace("_input", "_label"))
                label = (self.sysfs.read_text(label_file, "") or "").lower()

                if name in ("k10temp", "coretemp", "zenpower", "asus-ec-sensors"):
                    if cpu_temp is None or "tctl" in label or "package" in label or "cpu" in label:
                        cpu_temp = deg
                elif name in ("amdgpu", "nouveau", "nvidia"):
                    if gpu_temp is None or "edge" in label or "gpu" in label:
                        gpu_temp = deg
                elif name == "acpitz" and cpu_temp is None:
                    cpu_temp = deg

        # Optional nvidia-smi fallback for proprietary NVIDIA driver
        if gpu_temp is None:
            gpu_temp = self._read_nvidia_temp()

        return cpu_temp, gpu_temp

    @staticmethod
    def _read_nvidia_temp() -> float | None:
        from .sysfs import is_command_available, run_cmd

        if not is_command_available("nvidia-smi"):
            return None
        rc, out, _ = run_cmd(
            ["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
            timeout=1.5,
        )
        if rc == 0 and out:
            try:
                return float(out.splitlines()[0].strip())
            except ValueError:
                return None
        return None

    def _read_fans(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for hwmon in self._hwmon_dirs():
            name = (self.sysfs.read_text(hwmon / "name", "") or "").lower()
            if name not in ("asus", "asus-ec-sensors", "asus_custom_fan_curve", "nb-wmi"):
                continue
            for fan_file in sorted(hwmon.glob("fan*_input")):
                rpm = self.sysfs.read_int(fan_file)
                if rpm is None or rpm < 0:
                    continue
                label_file = fan_file.with_name(fan_file.name.replace("_input", "_label"))
                label = (self.sysfs.read_text(label_file, "") or "").lower()
                if "gpu" in label:
                    result["gpu"] = rpm
                elif "mid" in label or "sys" in label:
                    result["mid"] = rpm
                elif "cpu" in label:
                    result["cpu"] = rpm
                else:
                    if "cpu" not in result:
                        result["cpu"] = rpm
                    elif "gpu" not in result:
                        result["gpu"] = rpm
                    elif "mid" not in result:
                        result["mid"] = rpm
        return result

    def _read_battery_info(self) -> tuple[int | None, float | None, bool | None, str]:
        ac_online: bool | None = None
        for ps in self.sysfs.glob("/sys/class/power_supply/*"):
            ps_type = (self.sysfs.read_text(ps / "type", "") or "").lower()
            if ps_type == "mains":
                online = self.sysfs.read_int(ps / "online")
                if online is not None:
                    ac_online = bool(online)
                    if ac_online:
                        break

        for ps in self.sysfs.glob("/sys/class/power_supply/BAT*"):
            cap = self.sysfs.read_int(ps / "capacity")
            status = self.sysfs.read_text(ps / "status", "Unknown") or "Unknown"
            watts: float | None = None

            power_uw = self.sysfs.read_int(ps / "power_now")
            if power_uw is not None and power_uw > 0:
                watts = round(power_uw / 1_000_000.0, 1)
            else:
                curr_ua = self.sysfs.read_int(ps / "current_now")
                volt_uv = self.sysfs.read_int(ps / "voltage_now")
                if curr_ua is not None and volt_uv is not None and curr_ua > 0 and volt_uv > 0:
                    watts = round((curr_ua * volt_uv) / 1e12, 1)

            if status.lower() == "discharging" and watts is not None:
                watts = -abs(watts)

            if ac_online is None:
                ac_online = status.lower() in ("charging", "full", "not charging")

            return cap, watts, ac_online, status

        return None, None, ac_online, "Unknown"
