"""Contextual editing chrome regression tests."""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QMessageBox

from pdfreader_lib import edit_objects as eo


@pytest.fixture
def chrome_window(qapp, make_pdf):
    from main import PdfReaderWindow

    original_question = QMessageBox.question
    original_restore = PdfReaderWindow._restore_session
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard)
    PdfReaderWindow._restore_session = lambda self, force=False: None
    PdfReaderWindow._do_restore_session = lambda self: None
    path = make_pdf(pages=1, label="chrome")
    win = PdfReaderWindow()
    win.show()
    win.open_pdf(str(path))
    win._do_render()
    qapp.processEvents()
    yield win
    win.close()
    qapp.processEvents()
    QMessageBox.question = original_question
    PdfReaderWindow._restore_session = original_restore


def test_context_toolbar_is_hidden_when_nothing_is_selected(chrome_window, qapp):
    win = chrome_window
    assert win.context_toolbar.isVisible() is False

    text_object = eo.EditObject(
        oid="chrome-text",
        kind=eo.TEXT_KIND,
        page_index=0,
        rect=(40, 40, 220, 90),
        text="Hello",
        style=eo.TextStyle(font_family="Helvetica", font_size=14),
    )
    win._on_edit_selection_changed(text_object)
    assert win.context_toolbar.isVisible() is True

    win._on_edit_selection_changed(None)
    assert win.context_toolbar.isVisible() is False


def test_context_toolbar_does_not_show_a_hint_when_hidden(chrome_window, qapp):
    win = chrome_window
    win._on_edit_selection_changed(None)
    assert win.context_toolbar.isVisible() is False
    assert win._ctx_hint.isVisible() is False
