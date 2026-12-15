"""Unified Qt6 shim supporting both PyQt6 (Debian apt) and PySide6."""

from __future__ import annotations

import os

_PREFER = os.environ.get("GHELPER_QT_BINDING", "").lower()

if _PREFER == "pyside6":
    _ORDER = ("PySide6", "PyQt6")
else:
    _ORDER = ("PyQt6", "PySide6")

QT_BINDING = ""

for _candidate in _ORDER:
    try:
        if _candidate == "PyQt6":
            from PyQt6 import QtCore, QtGui, QtNetwork, QtWidgets
            from PyQt6.QtCore import pyqtSignal as Signal, pyqtSlot as Slot
            QT_BINDING = "PyQt6"
            break
        else:
            from PySide6 import QtCore, QtGui, QtNetwork, QtWidgets
            from PySide6.QtCore import Signal, Slot
            QT_BINDING = "PySide6"
            break
    except ImportError:
        continue

if not QT_BINDING:
    raise ImportError(
        "Neither PyQt6 nor PySide6 is installed. "
        "On Debian/Ubuntu install `python3-pyqt6` or `pip install PyQt6`."
    )

__all__ = ["QtCore", "QtGui", "QtNetwork", "QtWidgets", "Signal", "Slot", "QT_BINDING"]
