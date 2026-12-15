"""Main G-Helper Linux application controller, automation loop, and entry point."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .backends import (
    BatteryBackend,
    DisplayBackend,
    GpuBackend,
    KeyboardBackend,
    PerformanceBackend,
    SensorsBackend,
)
from .backends.gpu import GPU_ECO, GPU_STANDARD
from .backends.sysfs import detect_dmi_product
from .config import AppConfig
from .i18n import Translator
from .ui.extra_dialog import ExtraDialog
from .ui.fans_dialog import FansDialog
from .ui.main_window import MainWindow
from .ui.qt import QtCore, QtNetwork, QtWidgets
from .ui.tray import TrayManager


SINGLE_INSTANCE_SOCKET = "ghelper-linux-single-instance"


class GHelperController:
    """Coordinates backends, automation rules (AC/Battery), UI windows, and system tray."""

    def __init__(self, app: QtWidgets.QApplication, start_minimized: bool = False) -> None:
        self.app = app
        self.app.setQuitOnLastWindowClosed(False)

        self.config = AppConfig()
        self.t = Translator(self.config.get_string("language", ""))

        self.perf = PerformanceBackend()
        self.gpu = GpuBackend()
        self.battery = BatteryBackend()
        self.display = DisplayBackend()
        self.kbd = KeyboardBackend()
        self.sensors = SensorsBackend()

        self._last_ac: bool | None = None
        self._fans_dialog: FansDialog | None = None
        self._extra_dialog: ExtraDialog | None = None

        callbacks = {
            "set_perf_mode": self.set_perf_mode,
            "set_gpu_mode": self.set_gpu_mode,
            "kill_gpu_apps": self.kill_gpu_apps,
            "open_fans": self.open_fans,
            "open_extra": self.open_extra,
            "toggle_screen_auto": self.toggle_screen_auto,
            "set_refresh": self.set_refresh,
            "set_max_refresh": self.set_max_refresh,
            "toggle_overdrive": self.toggle_overdrive,
            "set_aura": self.set_aura,
            "toggle_fn_lock": self.toggle_fn_lock,
            "set_battery_limit": self.set_battery_limit,
            "is_autostart": self.is_autostart_enabled,
            "set_autostart": self.set_autostart,
            "toggle_window": self.toggle_window,
            "quit_app": self.quit_app,
        }

        self.window = MainWindow(
            self.config,
            self.t,
            detect_dmi_product(),
            callbacks,
        )
        self.tray = TrayManager(self.t, callbacks)
        if QtWidgets.QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

        self._apply_startup_state()
        self.refresh_all_ui()

        if not start_minimized:
            self.window.position_near_tray()
            self.window.show()

        self._timer = QtCore.QTimer()
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    def _apply_startup_state(self) -> None:
        limit = self.config.get_int("charge_limit", 80)
        if self.battery.is_supported():
            self.battery.set_charge_limit(limit)

        snap = self.sensors.read_snapshot()
        self._last_ac = snap.ac_online
        self._run_auto_rules(snap.ac_online, force=True)

    def _on_tick(self) -> None:
        snap = self.sensors.read_snapshot()
        if snap.ac_online is not None and snap.ac_online != self._last_ac:
            self._last_ac = snap.ac_online
            self._run_auto_rules(snap.ac_online, force=False)

        self.window.update_telemetry(snap)

        gpu_mode = self.gpu.get_mode()
        cpu_str = f"CPU {snap.cpu_temp_c:.0f}°C" if snap.cpu_temp_c is not None else "CPU --"
        gpu_str = f"GPU {snap.gpu_temp_c:.0f}°C" if snap.gpu_temp_c is not None else ""
        bat_str = f"Bat {snap.battery_percent}%" if snap.battery_percent is not None else ""
        tip = " | ".join(p for p in ("G-Helper", cpu_str, gpu_str, bat_str) if p)
        self.tray.update_status(gpu_mode, tip)

    def _run_auto_rules(self, ac_online: bool | None, force: bool = False) -> None:
        if ac_online is None:
            return

        # Optimized GPU Mode: Eco on battery, Standard on AC
        if self.config.get_bool("optimized_gpu", False) and self.gpu.supports_eco():
            current_gpu = self.gpu.get_mode()
            if current_gpu != 2:  # Do not override Ultimate MUX mode automatically
                target_gpu = GPU_STANDARD if ac_online else GPU_ECO
                if current_gpu != target_gpu:
                    self.gpu.set_mode(target_gpu)

        # Auto Screen Refresh Rate: 60Hz on battery, maxHz on AC
        if self.config.get_bool("screen_auto", False):
            _, cur_hz, rates = self.display.get_refresh_info()
            if rates:
                target_hz = max(rates) if ac_online else (60 if 60 in rates else min(rates))
                if force or cur_hz != target_hz:
                    self.display.set_refresh_rate(target_hz)

    def refresh_all_ui(self) -> None:
        perf_mode = self.perf.get_mode() if self.perf.is_supported() else self.config.get_int("performance_mode", 0)
        gpu_mode = self.gpu.get_mode()
        optimized = self.config.get_bool("optimized_gpu", False)
        screen_auto = self.config.get_bool("screen_auto", False)
        _, cur_hz, rates = self.display.get_refresh_info()
        max_hz = max(rates) if rates else 144

        hardware_ready = (
            self.perf.is_supported()
            or self.gpu.supports_eco()
            or self.battery.is_supported()
            or self.kbd.supports_backlight()
        )

        self.window.update_modes_ui(
            perf_mode=perf_mode,
            gpu_mode=gpu_mode,
            optimized_gpu=optimized,
            eco_supported=self.gpu.supports_eco(),
            mux_supported=self.gpu.supports_mux(),
            screen_auto=screen_auto,
            current_hz=cur_hz,
            max_hz=max_hz,
            overdrive=self.display.get_overdrive(),
            overdrive_supported=self.display.supports_overdrive(),
            fn_lock=self.kbd.get_fn_lock(),
            fn_lock_supported=self.kbd.supports_fn_lock(),
            hardware_ready=hardware_ready,
        )
        self.window.update_telemetry(self.sensors.read_snapshot())
        self.tray.update_status(gpu_mode, "G-Helper")

    def set_perf_mode(self, mode: int) -> None:
        self.config.set("performance_mode", mode)
        self.perf.set_mode(mode)
        default_pp = {0: "balanced", 1: "performance", 2: "power-saver"}.get(mode, "balanced")
        pp = self.config.get_string(f"powermode_{mode}", default_pp)
        self.perf.set_os_power_profile(pp)

        if self.config.get_mode_int("auto_fans", 0, mode) == 1:
            for fan in ("CPU", "GPU", "Mid"):
                curve = self.config.get_fan_curve(mode, fan)
                if curve:
                    self.perf.apply_fan_curve(mode, fan, curve)
        self.refresh_all_ui()

    def set_gpu_mode(self, mode: int, optimized: bool) -> None:
        self.config.set("optimized_gpu", 1 if optimized else 0)
        if optimized:
            snap = self.sensors.read_snapshot()
            target = GPU_STANDARD if snap.ac_online is not False else GPU_ECO
            ok, reboot_needed, msg = self.gpu.set_mode(target)
        else:
            ok, reboot_needed, msg = self.gpu.set_mode(mode)

        if ok and reboot_needed:
            QtWidgets.QMessageBox.information(self.window, "G-Helper", self.t.tr("reboot_required"))
        elif not ok and msg and self.gpu.supports_eco():
            QtWidgets.QMessageBox.warning(self.window, "G-Helper", msg)
        self.refresh_all_ui()

    def kill_gpu_apps(self) -> None:
        self.gpu.kill_gpu_apps()

    def toggle_screen_auto(self) -> None:
        new_val = not self.config.get_bool("screen_auto", False)
        self.config.set("screen_auto", 1 if new_val else 0)
        if new_val:
            snap = self.sensors.read_snapshot()
            self._run_auto_rules(snap.ac_online, force=True)
        self.refresh_all_ui()

    def set_refresh(self, hz: int) -> None:
        self.config.set("screen_auto", 0)
        self.display.set_refresh_rate(hz)
        self.refresh_all_ui()

    def set_max_refresh(self) -> None:
        _, _, rates = self.display.get_refresh_info()
        self.set_refresh(max(rates) if rates else 144)

    def toggle_overdrive(self) -> None:
        cur = self.display.get_overdrive()
        self.display.set_overdrive(not cur)
        self.refresh_all_ui()

    def set_aura(self, mode_name: str, hex_color: str) -> None:
        self.config.set("aura_mode", mode_name)
        self.config.set("aura_color", hex_color)
        speed = self.config.get_int("aura_speed", 1)
        self.kbd.set_aura(mode_name, hex_color, speed)

    def toggle_fn_lock(self) -> None:
        cur = self.kbd.get_fn_lock()
        self.kbd.set_fn_lock(not cur)
        self.refresh_all_ui()

    def set_battery_limit(self, limit: int) -> None:
        self.config.set("charge_limit", limit)
        self.battery.set_charge_limit(limit)

    def open_fans(self) -> None:
        if self._fans_dialog is None:
            self._fans_dialog = FansDialog(
                self.config,
                self.t,
                self.perf,
                self.window.palette,
                on_apply_callback=self.refresh_all_ui,
                parent=self.window,
            )
        self._fans_dialog.apply_theme(self.window.palette)
        self._fans_dialog.load_mode(self.config.get_int("performance_mode", 0))
        self._fans_dialog.show()
        self._fans_dialog.raise_()
        self._fans_dialog.activateWindow()

    def open_extra(self) -> None:
        if self._extra_dialog is None:
            self._extra_dialog = ExtraDialog(
                self.config,
                self.t,
                self.perf,
                self.gpu,
                self.display,
                self.kbd,
                self.battery,
                self.window.palette,
                on_prefs_changed=self._on_prefs_changed,
                parent=self.window,
            )
        self._extra_dialog.refresh_state()
        self._extra_dialog.show()
        self._extra_dialog.raise_()
        self._extra_dialog.activateWindow()

    def _on_prefs_changed(self) -> None:
        self.window.apply_theme()
        self.window.retranslate()
        self.tray.retranslate()
        if self._fans_dialog is not None:
            self._fans_dialog.apply_theme(self.window.palette)
        if self._extra_dialog is not None:
            self._extra_dialog.setStyleSheet(self.window.styleSheet())
        self.refresh_all_ui()

    @staticmethod
    def _autostart_file() -> Path:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        base = Path(xdg) if xdg else Path.home() / ".config"
        return base / "autostart" / "ghelper-linux.desktop"

    def is_autostart_enabled(self) -> bool:
        return self._autostart_file().exists()

    def set_autostart(self, enabled: bool) -> None:
        path = self._autostart_file()
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            exec_cmd = f"{sys.executable} -m ghelper_linux --minimized"
            path.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=G-Helper\n"
                "Comment=Lightweight control tool for ASUS laptops\n"
                f"Exec={exec_cmd}\n"
                "Terminal=false\n"
                "Categories=Utility;System;\n"
                "X-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        elif path.exists():
            path.unlink()

    def toggle_window(self) -> None:
        if self.window.isVisible():
            self.window.hide()
        else:
            self.refresh_all_ui()
            self.window.position_near_tray()
            self.window.show()
            self.window.raise_()
            self.window.activateWindow()

    def quit_app(self) -> None:
        self._timer.stop()
        self.tray.hide()
        self.app.quit()


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    start_minimized = "--minimized" in args

    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("G-Helper")
    app.setOrganizationName("G-Helper Linux")

    # Single-instance guard via QLocalSocket/QLocalServer
    probe = QtNetwork.QLocalSocket()
    probe.connectToServer(SINGLE_INSTANCE_SOCKET)
    if probe.waitForConnected(250):
        probe.write(b"SHOW")
        probe.waitForBytesWritten(250)
        probe.disconnectFromServer()
        return 0

    QtNetwork.QLocalServer.removeServer(SINGLE_INSTANCE_SOCKET)
    server = QtNetwork.QLocalServer()
    server.listen(SINGLE_INSTANCE_SOCKET)

    controller = GHelperController(app, start_minimized=start_minimized)

    def _on_second_instance() -> None:
        conn = server.nextPendingConnection()
        if conn:
            conn.close()
        if not controller.window.isVisible():
            controller.toggle_window()
        else:
            controller.window.raise_()
            controller.window.activateWindow()

    server.newConnection.connect(_on_second_instance)
    return app.exec()
