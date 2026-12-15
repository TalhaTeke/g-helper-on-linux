"""GPU mode switching backend (Eco, Standard, Ultimate) via supergfxctl or sysfs."""

from __future__ import annotations

import os
import signal

from .dbus_clients import SupergfxClient
from .sysfs import SysfsHelper, is_command_available, run_cmd


# Matches G-Helper's AsusGPU / GPUMode constants
GPU_ECO = 0
GPU_STANDARD = 1
GPU_ULTIMATE = 2


class GpuBackend:
    """Manages dGPU power/MUX modes and killing processes holding the dGPU."""

    DGPU_DISABLE_PATHS = [
        "/sys/class/firmware-attributes/asus-armoury/attributes/dgpu_disable/current_value",
        "/sys/devices/platform/asus-nb-wmi/dgpu_disable",
    ]
    GPU_MUX_PATHS = [
        "/sys/class/firmware-attributes/asus-armoury/attributes/gpu_mux_mode/current_value",
        "/sys/devices/platform/asus-nb-wmi/gpu_mux_mode",
    ]

    PROTECTED_PROCS = {
        "xorg",
        "xwayland",
        "gnome-shell",
        "kwin_wayland",
        "kwin_x11",
        "plasmashell",
        "sway",
        "hyprland",
        "systemd",
        "dbus-daemon",
    }

    def __init__(
        self,
        sysfs: SysfsHelper | None = None,
        supergfx: SupergfxClient | None = None,
        runner=None,
    ) -> None:
        self.sysfs = sysfs or SysfsHelper()
        self.supergfx = supergfx or SupergfxClient(runner=runner)
        self._run = runner or (lambda cmd: run_cmd(cmd, timeout=5.0))

    def supports_eco(self) -> bool:
        return self.supergfx.is_available() or self.sysfs.find_first(self.DGPU_DISABLE_PATHS) is not None

    def supports_mux(self) -> bool:
        return self.supergfx.is_available() or self.sysfs.find_first(self.GPU_MUX_PATHS) is not None

    def get_mode(self) -> int:
        if self.supergfx.is_available():
            m = (self.supergfx.get_mode() or "").lower()
            if "integrated" in m:
                return GPU_ECO
            if "mux" in m:
                return GPU_ULTIMATE
            if "hybrid" in m:
                return GPU_STANDARD

        mux_p = self.sysfs.find_first(self.GPU_MUX_PATHS)
        if mux_p is not None and self.sysfs.read_int(mux_p) == 0:
            return GPU_ULTIMATE

        eco_p = self.sysfs.find_first(self.DGPU_DISABLE_PATHS)
        if eco_p is not None and self.sysfs.read_int(eco_p) == 1:
            return GPU_ECO

        return GPU_STANDARD

    def set_mode(self, mode: int) -> tuple[bool, bool, str]:
        """Returns (success, reboot_required, message_or_source)."""
        if self.supergfx.is_available():
            target = {
                GPU_ECO: "Integrated",
                GPU_STANDARD: "Hybrid",
                GPU_ULTIMATE: "AsusMuxDgpu",
            }.get(mode, "Hybrid")
            ok, msg = self.supergfx.set_mode(target)
            reboot_needed = mode == GPU_ULTIMATE or "reboot" in msg.lower()
            if ok:
                return True, reboot_needed, "supergfxctl"
            return False, reboot_needed, msg

        if mode == GPU_ULTIMATE:
            mux_p = self.sysfs.find_first(self.GPU_MUX_PATHS)
            if mux_p is None:
                return False, False, "GPU MUX sysfs node not found"
            ok, src = self.sysfs.write_text(mux_p, 0)
            return ok, ok, src

        # Switching away from Ultimate requires restoring MUX = 1
        mux_p = self.sysfs.find_first(self.GPU_MUX_PATHS)
        if mux_p is not None and self.sysfs.read_int(mux_p) == 0:
            ok, src = self.sysfs.write_text(mux_p, 1)
            return ok, ok, src

        eco_p = self.sysfs.find_first(self.DGPU_DISABLE_PATHS)
        if eco_p is None:
            return False, False, "dgpu_disable sysfs node not found"
        ok, src = self.sysfs.write_text(eco_p, 1 if mode == GPU_ECO else 0)
        return ok, False, src

    def kill_gpu_apps(self) -> list[int]:
        """Attempts to terminate user processes holding NVIDIA device nodes before Eco switch."""
        killed: list[int] = []
        if not is_command_available("fuser"):
            return killed

        dev_nodes = [str(p) for p in self.sysfs.glob("/dev/nvidia*")]
        if not dev_nodes:
            return killed

        rc, out, _ = self._run(["fuser", *dev_nodes])
        if rc != 0 or not out:
            return killed

        my_pid = os.getpid()
        for token in out.split():
            if not token.isdigit():
                continue
            pid = int(token)
            if pid == my_pid or pid <= 1:
                continue
            comm = (self.sysfs.read_text(f"/proc/{pid}/comm", "") or "").lower()
            if comm in self.PROTECTED_PROCS:
                continue
            try:
                os.kill(pid, signal.SIGTERM)
                killed.append(pid)
            except OSError:
                pass
        return killed
