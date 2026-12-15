"""System tray icon and context menu matching G-Helper's NotifyIcon."""

from __future__ import annotations

from typing import Callable

from ..i18n import Translator
from .icons import make_tray_icon
from .qt import QtGui, QtWidgets


class TrayManager(QtWidgets.QSystemTrayIcon):
    """System tray icon colored by active GPU mode with quick mode switcher menu."""

    def __init__(
        self,
        translator: Translator,
        callbacks: dict[str, Callable],
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(make_tray_icon(1), parent)
        self.t = translator
        self.cb = callbacks
        self.setToolTip("G-Helper")
        self._menu = QtWidgets.QMenu()
        self._build_menu()
        self.setContextMenu(self._menu)
        self.activated.connect(self._on_activated)

    def _build_menu(self) -> None:
        self._menu.clear()
        self.act_open = self._menu.addAction(self.t.tr("open"))
        self.act_open.triggered.connect(self.cb["toggle_window"])
        self._menu.addSeparator()

        self.act_silent = self._menu.addAction(self.t.tr("silent"))
        self.act_balanced = self._menu.addAction(self.t.tr("balanced"))
        self.act_turbo = self._menu.addAction(self.t.tr("turbo"))
        self.act_silent.triggered.connect(lambda: self.cb["set_perf_mode"](2))
        self.act_balanced.triggered.connect(lambda: self.cb["set_perf_mode"](0))
        self.act_turbo.triggered.connect(lambda: self.cb["set_perf_mode"](1))

        self._menu.addSeparator()
        self.act_eco = self._menu.addAction(self.t.tr("eco"))
        self.act_standard = self._menu.addAction(self.t.tr("standard"))
        self.act_ultimate = self._menu.addAction(self.t.tr("ultimate"))
        self.act_optimized = self._menu.addAction(self.t.tr("optimized"))
        self.act_eco.triggered.connect(lambda: self.cb["set_gpu_mode"](0, False))
        self.act_standard.triggered.connect(lambda: self.cb["set_gpu_mode"](1, False))
        self.act_ultimate.triggered.connect(lambda: self.cb["set_gpu_mode"](2, False))
        self.act_optimized.triggered.connect(lambda: self.cb["set_gpu_mode"](-1, True))

        self._menu.addSeparator()
        self.act_quit = self._menu.addAction(self.t.tr("quit"))
        self.act_quit.triggered.connect(self.cb["quit_app"])

    def update_status(self, gpu_mode: int, tooltip: str) -> None:
        self.setIcon(make_tray_icon(gpu_mode))
        self.setToolTip(tooltip)

    def retranslate(self) -> None:
        self._build_menu()

    def _on_activated(self, reason: QtWidgets.QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QtWidgets.QSystemTrayIcon.ActivationReason.Trigger,
            QtWidgets.QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.cb["toggle_window"]()
