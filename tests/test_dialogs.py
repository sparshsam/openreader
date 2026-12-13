"""Tests for semantic dialog roles and readability."""

from __future__ import annotations

from pdfreader_lib import dialogs


def test_show_warning_uses_warning_role_and_safe_buttons(qapp, monkeypatch):
    captured = {}

    def fake_run(box):
        captured["box"] = box
        return "ok"

    monkeypatch.setattr(dialogs, "_run_message_box", fake_run)
    result = dialogs.show_message(None, "warning", "Signed Document", "Body text")

    box = captured["box"]
    assert result == "ok"
    assert box.property("messageRole") == "warning"
    assert box.text() == "Body text"
    assert box.windowTitle() == "Signed Document"
    assert [b.text() for b in box.buttons()] == ["OK"]
    assert box.buttons()[0].property("role") == "primary"


def test_save_discard_cancel_roles_and_result(qapp, monkeypatch):
    captured = {}

    def fake_run(box):
        captured["box"] = box
        return "discard"

    monkeypatch.setattr(dialogs, "_run_message_box", fake_run)
    result = dialogs.question_save_discard_cancel(
        None, "Unsaved Changes", "Save before closing?"
    )

    assert result == "discard"
    roles = {b.text(): b.property("role") for b in captured["box"].buttons()}
    assert roles["Save"] == "primary"
    assert roles["Discard"] == "destructive"
    assert roles["Cancel"] == "secondary"


def test_destructive_button_is_not_filled_bright_red(qapp, monkeypatch):
    captured = {}

    def fake_run(box):
        captured["box"] = box
        return "ok"

    monkeypatch.setattr(dialogs, "_run_message_box", fake_run)
    dialogs.show_message(
        None, "warning", "Delete", "Body",
        buttons=("Delete", "Cancel"), default="Cancel", destructive={"Delete"},
    )
    qss = captured["box"].styleSheet()
    assert 'QPushButton[role="destructive"]' in qss
    assert "background: transparent" in qss
