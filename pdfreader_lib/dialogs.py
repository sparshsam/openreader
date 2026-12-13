"""Semantic message boxes with restrained, readable roles.

Warning and error dialogs use a neutral surface and a semantic icon. Color is
an accent, never a large saturated background. Destructive actions are outlined,
not filled bright red; the safe action is always available as the default.
"""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QStyle

from . import ui_theme

_ICONS = {
    "info": QMessageBox.Icon.Information,
    "warning": QMessageBox.Icon.Warning,
    "error": QMessageBox.Icon.Critical,
    "success": QMessageBox.Icon.Information,
}


def _run_message_box(box: QMessageBox) -> str:
    box.exec()
    clicked = box.clickedButton()
    return clicked.text() if clicked is not None else ""


def show_message(
    parent,
    kind: str,
    title: str,
    text: str,
    detail: str | None = None,
    buttons: tuple[str, ...] = ("OK",),
    default: str = "OK",
    destructive: set[str] | None = None,
    dark: bool = False,
) -> str:
    """Show a semantic message box and return the clicked label, lower-cased."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(text)
    if detail:
        box.setInformativeText(detail)
    box.setIcon(_ICONS.get(kind, QMessageBox.Icon.Information))
    if kind == "success":
        icon = (parent or box).style().standardIcon(
            QStyle.StandardPixmap.SP_DialogApplyButton
        )
        box.setIconPixmap(icon.pixmap(32, 32))
    box.setProperty("messageRole", kind)

    destructive = set(destructive or ())
    added: dict[str, object] = {}
    roles: dict[object, str] = {}
    for label in buttons:
        if label in destructive:
            role = "destructive"
            qrole = QMessageBox.ButtonRole.DestructiveRole
        elif label == default:
            role = "primary"
            qrole = QMessageBox.ButtonRole.AcceptRole
        else:
            role = "secondary"
            qrole = QMessageBox.ButtonRole.RejectRole
        added[label] = box.addButton(label, qrole)
        roles[added[label]] = role

    if default in added:
        box.setDefaultButton(added[default])
    box.setStyleSheet(ui_theme.dialog_qss(dark))
    for button, role in roles.items():
        button.setProperty("role", role)
        button.style().unpolish(button)
        button.style().polish(button)

    clicked = _run_message_box(box)
    return (clicked or default).strip().lower()


def question_save_discard_cancel(
    parent,
    title: str,
    text: str,
    detail: str | None = None,
    dark: bool = False,
) -> str:
    """Return ``save``, ``discard`` or ``cancel``."""
    result = show_message(
        parent,
        "warning",
        title,
        text,
        detail=detail,
        buttons=("Save", "Discard", "Cancel"),
        default="Save",
        destructive={"Discard"},
        dark=dark,
    )
    return {"save": "save", "discard": "discard", "cancel": "cancel"}.get(
        result, "cancel"
    )
