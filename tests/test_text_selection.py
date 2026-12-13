"""Text selection and copy regression tests (v1.3.0 refinement)."""

from __future__ import annotations

import fitz
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from pdfreader_lib import form_fields  # noqa: F401  (keeps import order stable)


@pytest.fixture
def selection_window(qapp, make_pdf):
    from main import PdfReaderWindow

    path = make_pdf(pages=2, body="Selection body text for testing.")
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


def _zoom(win):
    return win._continuous_layout_zoom or win.current_render_zoom


def _local_for_pdf_point(win, page, point):
    border = 1 if win._continuous_mode else 0
    return QPoint(
        int((point.x - page.rect.x0) * _zoom(win)) + border,
        int((point.y - page.rect.y0) * _zoom(win)) + border,
    )


def _first_line_rect(page):
    words = page.get_text("words")
    first = fitz.Rect(words[0][:4])
    second = fitz.Rect(words[1][:4]) if len(words) > 1 else first
    return first | second


def _mouse(widget, event_type, local):
    event = QMouseEvent(
        event_type,
        QPointF(local),
        QPointF(widget.mapToGlobal(local)),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier,
    )
    if event_type == QEvent.MouseButtonPress:
        widget.mousePressEvent(event)
    elif event_type == QEvent.MouseButtonRelease:
        widget.mouseReleaseEvent(event)
    elif event_type == QEvent.MouseButtonDblClick:
        widget.mouseDoubleClickEvent(event)


def test_continuous_pages_are_selectable_labels(selection_window):
    from main import PdfPageLabel

    win, _path = selection_window
    assert win._continuous_mode is True
    assert win._continuous_pages
    assert all(isinstance(label, PdfPageLabel) for label in win._continuous_pages)


def test_same_page_drag_selects_text_in_continuous_mode(selection_window, qapp):
    win, _path = selection_window
    label = win._continuous_pages[0]
    page = win.document.load_page(0)
    line = _first_line_rect(page)
    start = _local_for_pdf_point(win, page, fitz.Point(line.x0, line.y0))
    end = _local_for_pdf_point(win, page, fitz.Point(line.x1, line.y1))
    start = QPoint(start.x() - 4, start.y() - 4)
    end = QPoint(end.x() + 4, end.y() + 4)

    _mouse(label, QEvent.MouseButtonPress, start)
    label.drag_current = end
    _mouse(label, QEvent.MouseButtonRelease, end)
    win._do_render()
    qapp.processEvents()

    assert "Page 1" in win.selected_text
    assert win._selection_pages.get(0)


def test_single_page_drag_selects_text(selection_window, qapp):
    win, _path = selection_window
    win._continuous_mode = False
    win._do_render()
    qapp.processEvents()
    label = win.page_label
    page = win.document.load_page(0)
    line = _first_line_rect(page)
    start = _local_for_pdf_point(win, page, fitz.Point(line.x0, line.y0))
    end = _local_for_pdf_point(win, page, fitz.Point(line.x1, line.y1))

    _mouse(label, QEvent.MouseButtonPress, QPoint(start.x() - 4, start.y() - 4))
    label.drag_current = QPoint(end.x() + 4, end.y() + 4)
    _mouse(label, QEvent.MouseButtonRelease, QPoint(end.x() + 4, end.y() + 4))
    win._do_render()
    qapp.processEvents()

    assert "Page 1" in win.selected_text
    assert win._selection_pages.get(0)


def test_cross_page_selection_collects_both_pages(selection_window, qapp):
    win, _path = selection_window
    page0 = win.document.load_page(0)
    page1 = win.document.load_page(1)
    label0 = win._continuous_pages[0]
    label1 = win._continuous_pages[1]
    line0 = _first_line_rect(page0)
    line1 = _first_line_rect(page1)
    start_local = _local_for_pdf_point(
        win, page0, fitz.Point(line0.x0, line0.y0)
    )
    end_local = _local_for_pdf_point(
        win, page1, fitz.Point(line1.x1, line1.y1)
    )
    start_global = label0.mapToGlobal(start_local)
    end_global = label1.mapToGlobal(end_local)

    win._on_page_selection_drag(0, start_global, start_global, "start")
    win._on_page_selection_drag(0, start_global, end_global, "finish")
    win._do_render()
    qapp.processEvents()

    assert "Page 1" in win.selected_text
    assert "Page 2" in win.selected_text
    assert set(win._selection_pages) == {0, 1}
    assert win._selection_cross_page is True


def test_double_click_selects_a_word(selection_window, qapp):
    win, _path = selection_window
    label = win._continuous_pages[0]
    page = win.document.load_page(0)
    word = page.get_text("words")[0]
    center = _local_for_pdf_point(
        win, page, fitz.Point((word[0] + word[2]) / 2, (word[1] + word[3]) / 2)
    )
    _mouse(label, QEvent.MouseButtonDblClick, center)
    win._do_render()
    qapp.processEvents()
    assert win.selected_text == str(word[4])


def test_select_all_and_copy(selection_window):
    win, _path = selection_window
    win._select_all_on_page(0)
    assert "Page 1" in win.selected_text
    rects = win._selection_pages.get(0)
    assert rects
    # Select All highlights text runs, not one giant page rectangle.
    page = win.document.load_page(0)
    assert all(rect.height < page.rect.height for rect in rects)
    win.copy_selected_text()
    assert QApplication.clipboard().text() == win.selected_text
