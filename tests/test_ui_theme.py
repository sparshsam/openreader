"""Tests for the lightweight UI token system (v1.3.0 refinement)."""

from __future__ import annotations

from pdfreader_lib import ui_theme


def test_tokens_define_all_semantic_roles():
    for dark in (False, True):
        t = ui_theme.tokens(dark)
        assert t.accent
        assert t.text != t.surface
        for kind in ("error", "warning", "success", "info"):
            assert ui_theme.semantic(kind, dark)
            assert ui_theme.semantic(f"{kind}_ink", dark)
            assert ui_theme.semantic(f"{kind}_soft", dark)


def test_semantic_text_contrast_is_readable():
    for dark in (False, True):
        t = ui_theme.tokens(dark)
        assert ui_theme.contrast_ratio(t.text, t.surface) >= 4.5
        for kind in ("error", "warning", "success", "info"):
            assert ui_theme.contrast_ratio(
                ui_theme.semantic(f"{kind}_ink", dark), t.surface
            ) >= 4.5


def test_inactive_overlay_is_transparent_and_active_uses_paper_and_ink():
    inactive = ui_theme.form_overlay_qss(
        dark=False,
        paper="#fefefe",
        ink="#112233",
        font_family="Helvetica",
        font_size=12,
        align="left",
        multiline=False,
        combo=False,
        active=False,
    )
    assert "color: transparent" in inactive
    assert "background: transparent" in inactive

    active = ui_theme.form_overlay_qss(
        dark=False,
        paper="#fefefe",
        ink="#112233",
        font_family="Helvetica",
        font_size=12,
        align="left",
        multiline=False,
        combo=False,
        active=True,
    )
    assert "background: #fefefe" in active
    assert "color: #112233" in active
    assert "font-size: 12px" in active
    assert "font-family" in active


def test_combo_arrow_hidden_when_inactive():
    inactive = ui_theme.form_overlay_qss(
        dark=True,
        paper="#222327",
        ink="#ececed",
        font_family="Helvetica",
        font_size=12,
        align="left",
        multiline=False,
        combo=True,
        active=False,
    )
    assert "QComboBox::drop-down" in inactive
    assert "width: 0px" in inactive


def test_checkbox_hit_target_hides_native_indicator():
    qss = ui_theme.checkbox_hit_qss(False, active=False)
    assert "::indicator" in qss
    assert "width: 0px" in qss
    active = ui_theme.checkbox_hit_qss(False, active=True)
    assert "border: 1px solid" in active


def test_field_outline_roles():
    editable = ui_theme.field_outline(False, required_empty=False, readonly=False, hover=False)
    required = ui_theme.field_outline(False, required_empty=True, readonly=False, hover=False)
    readonly = ui_theme.field_outline(False, required_empty=False, readonly=True, hover=False)
    assert editable[0] != required[0]
    assert readonly[1].name.endswith("DashLine")
