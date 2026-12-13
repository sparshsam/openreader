"""Native-first form rendering tests (v1.3.0 refinement)."""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QLabel, QMessageBox, QRadioButton

from pdfreader_lib import form_fields as ff
from tests._form_fixtures import make_form_fixture


@pytest.fixture
def form_window(qapp, tmp_path):
    from main import PdfReaderWindow

    path = tmp_path / "form.pdf"
    make_form_fixture(str(path))
    original_question = QMessageBox.question
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard)
    original_restore = PdfReaderWindow._restore_session
    PdfReaderWindow._restore_session = lambda self, force=False: None
    PdfReaderWindow._do_restore_session = lambda self: None
    win = PdfReaderWindow()
    win.show()
    win.open_pdf(str(path))
    win._do_render()
    qapp.processEvents()
    yield win, path
    win.close()
    qapp.processEvents()
    QMessageBox.question = original_question
    PdfReaderWindow._restore_session = original_restore


def _field(controller, name):
    return next(f for f in controller.fields if f.name == name)


def test_inactive_overlay_is_transparent_and_focus_uses_page_paper(
    form_window, qapp
):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "fullname")
    widget = controller._field_widgets[field.name][0]

    inactive = widget.styleSheet()
    assert "color: transparent" in inactive
    assert "background: transparent" in inactive
    assert "border: 1px solid transparent" in inactive

    widget.setFocus()
    qapp.processEvents()
    active = widget.styleSheet()
    assert "color: #000000" in active
    assert "background: #" in active
    assert "border: 1px solid #" in active
    assert "font-family" in active
    assert widget.font().pixelSize() > 0


def test_paper_sampling_handles_non_white_backgrounds(form_window):
    win, _path = form_window
    controller = win._form_for_current()
    label = QLabel()
    pixmap = QPixmap(100, 100)
    pixmap.fill(QColor("#336699"))
    label.setPixmap(pixmap)
    field = ff.FormField(name="colored", page_index=0, rect=(10, 10, 60, 30))
    page_rect = fitz.Rect(0, 0, 100, 100)
    assert controller._sample_paper(label, field, page_rect) == "#336699"


def test_native_typography_drives_overlay_font(form_window, qapp):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "fullname")
    widget = controller._field_widgets[field.name][0]
    widget.setFocus()
    qapp.processEvents()
    # Fixture uses Helv 0 (auto); the editor maps to Helvetica and estimates a
    # size from the field height rather than using an app-default size.
    assert widget.font().family() == "Helvetica"
    assert 8 <= widget.font().pixelSize() <= 18


def test_checkbox_hit_target_hides_indicator_and_updates_native_value(
    form_window, qapp
):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "agree")
    widget = controller._field_widgets[field.name][0]
    assert "::indicator" in widget.styleSheet()
    assert "width: 0px" in widget.styleSheet()
    assert "background: transparent" in widget.styleSheet()

    before = ff.get_field_value(win.document, field)
    widget.click()
    qapp.processEvents()
    assert controller.dirty is True
    assert ff.get_field_value(win.document, field) is (not before)


def test_radio_hit_targets_hide_indicators_and_update_group(form_window, qapp):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "gender")
    radios = [
        w for w in controller._field_widgets[field.name] if isinstance(w, QRadioButton)
    ]
    assert len(radios) == 2
    for radio in radios:
        assert "::indicator" in radio.styleSheet()
        assert "width: 0px" in radio.styleSheet()

    target = next(r for r in radios if r.toolTip() == "M")
    target.click()
    qapp.processEvents()
    assert controller.dirty is True
    assert ff.get_field_value(win.document, field) == "M"


def test_focused_editor_covers_native_value_with_opaque_paper(form_window, qapp):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "comments")
    widget = controller._field_widgets[field.name][0]
    widget.setFocus()
    qapp.processEvents()
    style = widget.styleSheet()
    assert "background: #" in style
    assert "transparent" not in style.split("background:")[1].split(";")[0]


def test_detached_radio_does_not_leave_a_stale_wrapper(form_window, qapp):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "gender")
    label = (
        win._continuous_pages[0]
        if win._continuous_mode
        else win.page_label
    )
    controller._clear_overlays(label)
    qapp.processEvents()
    # Must not raise RuntimeError or query a deleted QRadioButton.
    assert controller.current_value(field) == field.value


def test_radio_without_native_appearance_draws_fallback(form_window, qapp):
    win, _path = form_window
    controller = win._form_for_current()
    field = _field(controller, "gender")
    assert field.has_appearance is False
    radios = [
        w for w in controller._field_widgets[field.name] if isinstance(w, QRadioButton)
    ]
    target = next(r for r in radios if r.toolTip() == "M")
    target.setChecked(True)
    qapp.processEvents()
    image = target.grab().toImage()
    assert any(
        image.pixelColor(x, y).alpha() > 0
        for x in range(image.width())
        for y in range(image.height())
    )
