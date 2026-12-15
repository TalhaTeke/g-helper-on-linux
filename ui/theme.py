"""Exact G-Helper Dark/Light color palette and QSS stylesheet."""

from __future__ import annotations

from dataclasses import dataclass


COLOR_ECO = "#06b48a"
COLOR_STANDARD = "#3aaeef"
COLOR_TURBO = "#ff2020"
COLOR_CUSTOM = "#ff8000"
COLOR_GRAY = "#a8a8a8"


@dataclass(frozen=True)
class ThemePalette:
    dark: bool
    form_back: str
    card_back: str
    button_main: str
    button_second: str
    button_hover: str
    fore_main: str
    fore_muted: str
    border_main: str
    border_second: str
    chart_main: str
    chart_grid: str


DARK_PALETTE = ThemePalette(
    dark=True,
    form_back="#1c1c1c",
    card_back="#232323",
    button_main="#2e2e2e",
    button_second="#242424",
    button_hover="#383838",
    fore_main="#f0f0f0",
    fore_muted="#a8a8a8",
    border_main="#373737",
    border_second="#2a2a2a",
    chart_main="#232323",
    chart_grid="#464646",
)

LIGHT_PALETTE = ThemePalette(
    dark=False,
    form_back="#f2f2f2",
    card_back="#ffffff",
    button_main="#ffffff",
    button_second="#e8e8e8",
    button_hover="#e0e0e0",
    fore_main="#191919",
    fore_muted="#646464",
    border_main="#dcdcdc",
    border_second="#d7d7d7",
    chart_main="#ffffff",
    chart_grid="#c8c8c8",
)


def get_palette(dark: bool = True) -> ThemePalette:
    return DARK_PALETTE if dark else LIGHT_PALETTE


def build_stylesheet(p: ThemePalette) -> str:
    return f"""
    QWidget {{
        background-color: {p.form_back};
        color: {p.fore_main};
        font-family: "Segoe UI", "Inter", "Noto Sans", "Ubuntu", sans-serif;
        font-size: 9.5pt;
    }}
    QFrame#SectionCard {{
        background-color: {p.card_back};
        border: 1px solid {p.border_second};
        border-radius: 6px;
    }}
    QFrame#SectionCard QLabel {{
        background-color: transparent;
    }}
    QLabel#SectionTitle {{
        font-size: 9.5pt;
        font-weight: 700;
        color: {p.fore_main};
    }}
    QLabel#TelemetryLabel {{
        font-size: 8.5pt;
        color: {p.fore_muted};
    }}
    QLabel#SubTip {{
        font-size: 8pt;
        color: {p.fore_muted};
    }}
    QPushButton {{
        background-color: {p.button_main};
        color: {p.fore_main};
        border: 1px solid {p.border_main};
        border-radius: 5px;
        padding: 6px 10px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        background-color: {p.button_hover};
    }}
    QPushButton:disabled {{
        color: {p.fore_muted};
        background-color: {p.button_second};
    }}
    QPushButton#SecondaryButton {{
        background-color: {p.button_second};
        border: 1px solid {p.border_second};
    }}
    QPushButton#SecondaryButton:hover {{
        background-color: {p.button_hover};
    }}
    QComboBox {{
        background-color: {p.button_main};
        color: {p.fore_main};
        border: 1px solid {p.border_main};
        border-radius: 5px;
        padding: 5px 10px;
        min-height: 22px;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p.button_main};
        color: {p.fore_main};
        border: 1px solid {p.border_main};
        selection-background-color: {COLOR_STANDARD};
    }}
    QCheckBox {{
        background-color: transparent;
        spacing: 8px;
        color: {p.fore_main};
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 3px;
        border: 1px solid {p.border_main};
        background-color: {p.button_second};
    }}
    QCheckBox::indicator:checked {{
        background-color: {COLOR_STANDARD};
        border-color: {COLOR_STANDARD};
    }}
    QSlider::groove:horizontal {{
        border: none;
        height: 5px;
        background: {p.border_main};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {COLOR_STANDARD};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {p.fore_main};
        border: 2px solid {COLOR_STANDARD};
        width: 14px;
        height: 14px;
        margin: -5px 0;
        border-radius: 8px;
    }}
    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    """
