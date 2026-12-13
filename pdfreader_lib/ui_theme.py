"""Lightweight UI design tokens for OpenReader.

The system separates application chrome from document appearance. Tokens are
plain values so the future OpenReader Web implementation can reuse the same
semantic roles without importing Qt.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor


@dataclass(frozen=True)
class ThemeTokens:
    dark: bool
    app_bg: str
    surface: str
    surface_raised: str
    surface_inset: str
    border: str
    text: str
    text_secondary: str
    text_muted: str
    accent: str
    accent_soft: str
    error: str
    error_ink: str
    error_soft: str
    warning: str
    warning_ink: str
    warning_soft: str
    success: str
    success_ink: str
    success_soft: str
    info: str
    info_ink: str
    info_soft: str
    focus: str
    selection: str


_LIGHT = ThemeTokens(
    dark=False,
    app_bg="#f3f3f5",
    surface="#ffffff",
    surface_raised="#fbfbfc",
    surface_inset="#ececef",
    border="#dfe0e4",
    text="#1b1b1f",
    text_secondary="#55565c",
    text_muted="#7a7b82",
    accent="#ff255f",
    accent_soft="rgba(255, 37, 95, 0.10)",
    error="#b3261e",
    error_ink="#8c1d18",
    error_soft="#fdecea",
    warning="#8a5a00",
    warning_ink="#6b4600",
    warning_soft="#fff4e5",
    success="#1e7b45",
    success_ink="#17663a",
    success_soft="#e8f5ee",
    info="#1f5fa8",
    info_ink="#184a82",
    info_soft="#eaf2fb",
    focus="#ff255f",
    selection="rgba(255, 37, 95, 0.18)",
)

_DARK = ThemeTokens(
    dark=True,
    app_bg="#1a1b1e",
    surface="#222327",
    surface_raised="#2b2b31",
    surface_inset="#15161a",
    border="#34353b",
    text="#ececed",
    text_secondary="#c4c5ca",
    text_muted="#9b9ca4",
    accent="#ff4d7a",
    accent_soft="rgba(255, 77, 122, 0.16)",
    error="#f2b8b5",
    error_ink="#ffb4ab",
    error_soft="#3b1f1e",
    warning="#ffd180",
    warning_ink="#ffdfa6",
    warning_soft="#33270f",
    success="#7ddc9a",
    success_ink="#a8efbd",
    success_soft="#14301f",
    info="#9ccaff",
    info_ink="#bcd8ff",
    info_soft="#14243a",
    focus="#ff4d7a",
    selection="rgba(255, 77, 122, 0.22)",
)


def tokens(dark: bool) -> ThemeTokens:
    return _DARK if dark else _LIGHT


def semantic(kind: str, dark: bool) -> str:
    """Return a token by name, e.g. ``error``, ``error_ink``, ``warning_soft``."""
    try:
        return getattr(tokens(dark), kind)
    except AttributeError as exc:
        raise KeyError(f"unknown semantic token: {kind}") from exc


def _rgb(hex_color: str) -> tuple[float, float, float]:
    value = (hex_color or "#000000").lstrip("#")
    if len(value) == 8:
        value = value[:6]
    return tuple(int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _luminance(hex_color: str) -> float:
    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    r, g, b = _rgb(hex_color)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG contrast ratio for two hex colors."""
    first, second = _luminance(foreground), _luminance(background)
    if first < second:
        first, second = second, first
    return (first + 0.05) / (second + 0.05)


def form_overlay_qss(
    *,
    dark: bool,
    paper: str,
    ink: str,
    font_family: str,
    font_size: float,
    align: str,
    multiline: bool,
    combo: bool,
    active: bool,
    show_inactive_value: bool = False,
) -> str:
    """Style one form overlay.

    Inactive: fully transparent so the native PDF appearance is the only value.
    Active: opaque paper sampled from the page, with PDF-derived ink/typography.
    """
    t = tokens(dark)
    selector = "QComboBox" if combo else ("QTextEdit" if multiline else "QLineEdit")
    background = paper if active else "transparent"
    if active or show_inactive_value:
        color = ink
    else:
        color = "transparent"
    border = f"1px solid {t.focus}" if active else "1px solid transparent"
    qss = (
        f"{selector} {{ background: {background}; color: {color}; "
        f"border: {border}; border-radius: 2px; padding: 1px 2px; "
        f'font-family: "{font_family}"; font-size: {max(6, int(round(font_size)))}px; '
        f"selection-background-color: {t.selection}; }}"
    )
    if combo:
        width = "18px" if active else "0px"
        qss += f" {selector}::drop-down {{ width: {width}; border: none; }}"
    return qss


def checkbox_hit_qss(dark: bool, *, active: bool) -> str:
    """Transparent hit target; the native PDF indicator remains the only one."""
    t = tokens(dark)
    border = f"1px solid {t.focus}" if active else "1px solid transparent"
    return (
        "QCheckBox, QRadioButton { background: transparent; "
        f"border: {border}; border-radius: 2px; }}"
        "QCheckBox::indicator, QRadioButton::indicator { width: 0px; height: 0px; }"
    )


def field_outline(
    dark: bool, *, required_empty: bool, readonly: bool, hover: bool
) -> tuple[QColor, Qt.PenStyle, int]:
    """Outline-only field affordance; never fill over the document."""
    t = tokens(dark)
    if readonly:
        return QColor(t.text_muted), Qt.PenStyle.DashLine, 1
    if required_empty:
        return QColor(t.warning), Qt.PenStyle.SolidLine, 1
    color = QColor(t.accent)
    if not hover:
        color.setAlpha(90)
    return color, Qt.PenStyle.SolidLine, 1


def dialog_qss(dark: bool) -> str:
    t = tokens(dark)
    return (
        f"QMessageBox {{ background: {t.surface}; }}"
        f"QMessageBox QLabel {{ color: {t.text}; }}"
        "QMessageBox QPushButton { min-width: 84px; padding: 6px 12px; "
        "border-radius: 6px; }"
        f'QMessageBox QPushButton[role="primary"] {{ background: {t.accent}; '
        f"color: #ffffff; border: 1px solid {t.accent}; }}"
        f'QMessageBox QPushButton[role="destructive"] {{ background: transparent; '
        f"color: {t.error_ink}; border: 1px solid {t.error}; }}"
        f'QMessageBox QPushButton[role="secondary"] {{ background: {t.surface_raised}; '
        f"color: {t.text}; border: 1px solid {t.border}; }}"
    )
