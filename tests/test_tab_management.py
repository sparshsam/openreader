"""Tab lifecycle regression tests (v1.3.0 refinement)."""

from __future__ import annotations

import fitz
import pytest
from PySide6.QtWidgets import QMessageBox

from pdfreader_lib import dialogs


@pytest.fixture
def tab_paths(make_pdf):
    return [make_pdf(pages=1, label=f"doc{index}") for index in range(4)]


@pytest.fixture
def tab_window(qapp, tab_paths):
    from main import PdfReaderWindow

    original_question = QMessageBox.question
    original_restore = PdfReaderWindow._restore_session
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard)
    PdfReaderWindow._restore_session = lambda self, force=False: None
    PdfReaderWindow._do_restore_session = lambda self: None
    win = PdfReaderWindow()
    win.show()
    for path in tab_paths[:3]:
        win.open_pdf(str(path))
    qapp.processEvents()
    yield win, tab_paths
    win.close()
    qapp.processEvents()
    QMessageBox.question = original_question
    PdfReaderWindow._restore_session = original_restore


def test_tab_ids_are_monotonic_and_not_recycled(tab_window, qapp):
    win, paths = tab_window
    ids = list(win.tabs.keys())
    assert len(ids) == len(set(ids)) == 3
    first_id = ids[0]
    win._close_tab(first_id)
    qapp.processEvents()
    win.open_pdf(str(paths[3]))
    qapp.processEvents()
    assert all(tab_id > first_id for tab_id in win.tabs if tab_id != first_id)
    assert first_id not in win.tabs


def test_close_non_current_tab_preserves_current_document(tab_window, qapp):
    win, _paths = tab_window
    ids = list(win.tabs.keys())
    current_id = win.current_tab_id
    current_document = win.document
    win._close_tab(ids[0])
    qapp.processEvents()
    assert ids[0] not in win.tabs
    assert win.current_tab_id == current_id
    assert win.document is current_document


def test_close_current_uses_adjacent_in_memory_tab(tab_window, qapp):
    win, _paths = tab_window
    ids = list(win.tabs.keys())
    assert win.current_tab_id == ids[-1]
    fallback_id = ids[-2]
    fallback_document = win.tabs[fallback_id].document

    calls = []
    original_safe_open = win._safe_open_pdf
    win._safe_open_pdf = lambda path: calls.append(path) or original_safe_open(path)

    win._close_tab(ids[-1])
    qapp.processEvents()

    assert win.current_tab_id == fallback_id
    assert win.document is fallback_document
    assert calls == []


def test_cancel_preserves_dirty_tab_and_document(tab_window, qapp, monkeypatch):
    win, _paths = tab_window
    current_id = win.current_tab_id
    controller = win._form_for_current()
    controller.dirty = True
    document = win.document
    monkeypatch.setattr(dialogs, "_run_message_box", lambda box: "cancel")
    win._close_tab(current_id)
    qapp.processEvents()
    assert current_id in win.tabs
    assert win.document is document
    assert not document.is_closed


def test_discard_closes_dirty_tab(tab_window, qapp, monkeypatch):
    win, _paths = tab_window
    current_id = win.current_tab_id
    win._form_for_current().dirty = True
    monkeypatch.setattr(dialogs, "_run_message_box", lambda box: "discard")
    win._close_tab(current_id)
    qapp.processEvents()
    assert current_id not in win.tabs


def test_save_path_closes_dirty_tab(tab_window, qapp, monkeypatch):
    win, _paths = tab_window
    current_id = win.current_tab_id
    win._form_for_current().dirty = True
    saved = []
    win._save_tab = lambda tab_id: saved.append(tab_id) or True
    monkeypatch.setattr(dialogs, "_run_message_box", lambda box: "save")
    win._close_tab(current_id)
    qapp.processEvents()
    assert saved == [current_id]
    assert current_id not in win.tabs


def test_closing_last_tab_returns_to_empty_workspace(tab_window, qapp):
    win, _paths = tab_window
    for tab_id in list(win.tabs.keys()):
        win._close_tab(tab_id)
        qapp.processEvents()
    assert win.tabs == {}
    assert win.current_tab_id is None
    assert win.document is None
    assert win.tab_bar.count() == 0


def test_switch_away_and_back_preserves_selection_and_edit_controller(
    tab_window, qapp
):
    win, _paths = tab_window
    ids = list(win.tabs.keys())
    # Go to the first tab and give it a selection.
    win.tab_bar.setCurrentIndex(0)
    qapp.processEvents()
    first_id = win.current_tab_id
    win.selected_text = "remember me"
    win._selection_pages = {0: [fitz.Rect(10, 10, 50, 20)]}
    edit_controller = win._edit_for_current()
    assert edit_controller is not None

    win.tab_bar.setCurrentIndex(1)
    qapp.processEvents()
    win.tab_bar.setCurrentIndex(0)
    qapp.processEvents()

    assert win.current_tab_id == first_id
    assert win.selected_text == "remember me"
    assert win._selection_pages == {0: [fitz.Rect(10, 10, 50, 20)]}
    assert win._edit_for_current() is edit_controller


def test_ctrl_w_path_closes_current_tab(tab_window, qapp):
    win, _paths = tab_window
    current_id = win.current_tab_id
    win._close_current_tab()
    qapp.processEvents()
    assert current_id not in win.tabs


def test_restore_state_tolerates_a_closed_document(tab_window, qapp):
    win, _paths = tab_window
    tab_id = win.current_tab_id
    win.document.close()
    win._restore_state(tab_id)
    assert win.document is None
    assert win.page_count_label.text() == "/ 0"


def test_remaining_tabs_never_reference_closed_documents(tab_window, qapp):
    win, _paths = tab_window
    win._close_tab(win.current_tab_id)
    qapp.processEvents()
    for tab in win.tabs.values():
        assert tab.document is None or not tab.document.is_closed
    assert win.document is None or not win.document.is_closed
    for index in range(win.tab_bar.count()):
        win.tab_bar.setCurrentIndex(index)
        qapp.processEvents()
        assert win.document is None or not win.document.is_closed


def test_open_after_closing_every_tab(tab_window, qapp):
    win, paths = tab_window
    for tab_id in list(win.tabs.keys()):
        win._close_tab(tab_id)
        qapp.processEvents()
    assert win.tabs == {}
    win.open_pdf(str(paths[3]))
    qapp.processEvents()
    assert len(win.tabs) == 1
    assert win.document is not None and not win.document.is_closed
