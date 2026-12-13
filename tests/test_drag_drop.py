"""External PDF drag-and-drop regression tests."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox


@pytest.fixture
def drop_window(qapp, make_pdf):
    from main import PdfReaderWindow

    original_question = QMessageBox.question
    original_restore = PdfReaderWindow._restore_session
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard)
    PdfReaderWindow._restore_session = lambda self, force=False: None
    PdfReaderWindow._do_restore_session = lambda self: None
    win = PdfReaderWindow()
    win.show()
    qapp.processEvents()
    yield win
    win.close()
    qapp.processEvents()
    QMessageBox.question = original_question
    PdfReaderWindow._restore_session = original_restore


_KEEP_ALIVE = []


def _mime(paths):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    # Qt events hold a raw pointer to the mime data; keep it alive for the
    # duration of the test so deferred event delivery cannot crash.
    _KEEP_ALIVE.append(mime)
    return mime


def _drop(win, paths, *, target=None):
    target = target or win
    mime = _mime(paths)
    enter = QDragEnterEvent(
        QPoint(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(target, enter)
    drop = QDropEvent(
        QPointF(10, 10),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(target, drop)
    return enter, drop


def test_drop_opens_pdf_in_a_tab(drop_window, make_pdf, qapp):
    win = drop_window
    path = make_pdf(pages=1, label="dropped")
    enter, drop = _drop(win, [path])
    qapp.processEvents()
    assert enter.isAccepted()
    assert drop.isAccepted()
    assert len(win.tabs) == 1
    assert list(win.tabs.values())[0].path == str(path)


def test_drop_opens_multiple_pdfs(drop_window, make_pdf, qapp):
    win = drop_window
    first = make_pdf(pages=1, label="drop-a")
    second = make_pdf(pages=1, label="drop-b")
    _drop(win, [first, second])
    qapp.processEvents()
    assert len(win.tabs) == 2
    assert {tab.path for tab in win.tabs.values()} == {str(first), str(second)}


def test_drop_ignores_unsupported_files(drop_window, tmp_path, qapp):
    win = drop_window
    unsupported = tmp_path / "notes.txt"
    unsupported.write_text("not a pdf", encoding="utf-8")
    _enter, drop = _drop(win, [unsupported])
    assert drop.isAccepted()
    qapp.processEvents()
    assert len(win.tabs) == 0


def test_drop_is_ignored_while_a_modal_dialog_is_open(drop_window, make_pdf, qapp):
    win = drop_window
    path = make_pdf(pages=1, label="modal")
    dialog = QDialog(win)
    dialog.setModal(True)
    dialog.show()
    qapp.processEvents()
    _drop(win, [path])
    qapp.processEvents()
    assert len(win.tabs) == 0
    dialog.close()
    qapp.processEvents()


def test_drop_on_unrelated_dialog_is_ignored(drop_window, make_pdf, qapp):
    win = drop_window
    path = make_pdf(pages=1, label="unrelated")
    dialog = QDialog()
    dialog.show()
    qapp.processEvents()
    _drop(win, [path], target=dialog)
    qapp.processEvents()
    assert len(win.tabs) == 0
    dialog.close()
    qapp.processEvents()


def test_drop_on_continuous_page_child_is_routed(drop_window, make_pdf, qapp):
    win = drop_window
    path = make_pdf(pages=1, label="child")
    # The drop may land on the scroll viewport or a page label; the app-level
    # filter must route it through the window.
    target = win.scroll_area.viewport()
    _drop(win, [path], target=target)
    qapp.processEvents()
    assert len(win.tabs) == 1


@pytest.mark.parametrize(
    "surface",
    ["central", "scroll", "empty", "tabbar", "pagelabel"],
)
def test_drop_is_forwarded_directly_from_each_surface(
    drop_window, make_pdf, qapp, surface
):
    win = drop_window
    path = make_pdf(pages=1, label=f"surface-{surface}")
    targets = {
        "central": win.centralWidget(),
        "scroll": win.scroll_area,
        "empty": win.empty_state_widget,
        "tabbar": win.tab_bar,
        "pagelabel": win.page_label,
    }
    target = targets[surface]
    mime = _mime([path])
    enter = QDragEnterEvent(
        QPoint(5, 5),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    target.dragEnterEvent(enter)
    drop = QDropEvent(
        QPointF(5, 5),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    target.dropEvent(drop)
    qapp.processEvents()
    assert any(tab.path == str(path) for tab in win.tabs.values())
