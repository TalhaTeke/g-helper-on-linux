"""Battery charge limit backend using Linux power_supply sysfs or asusctl."""

from __future__ import annotations

from pathlib import Path

from .dbus_clients import AsusdClient
from .sysfs import SysfsHelper


class BatteryBackend:
    """Reads and updates battery charge limit (40% - 100%)."""

    def __init__(
        self,
        sysfs: SysfsHelper | None = None,
        asusd: AsusdClient | None = None,
    ) -> None:
        self.sysfs = sysfs or SysfsHelper()
        self.asusd = asusd or AsusdClient()

    def _find_threshold_path(self) -> Path | None:
        for bat in self.sysfs.glob("/sys/class/power_supply/BAT*"):
            cand = bat / "charge_control_end_threshold"
            if cand.exists():
                return cand
        return None

    def is_supported(self) -> bool:
        return self._find_threshold_path() is not None or self.asusd.is_available()

    def get_charge_limit(self) -> int | None:
        p = self._find_threshold_path()
        if p is not None:
            return self.sysfs.read_int(p)
        return None

    def set_charge_limit(self, limit: int) -> tuple[bool, str]:
        clamped = max(40, min(100, int(limit)))
        if self.asusd.is_available() and self.asusd.set_charge_limit(clamped):
            return True, "asusd"
        p = self._find_threshold_path()
        if p is not None:
            return self.sysfs.write_text(p, clamped)
        return False, "charge_control_end_threshold not found"
