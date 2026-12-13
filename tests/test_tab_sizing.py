"""Adaptive tab sizing tests for the final v1.3.0 tab experience."""

from __future__ import annotations

import pytest
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QMessageBox


@pytest.fixture
def sized_window(qapp, make_pdf):
    from main import PdfReaderWindow

    original_question = QMessageBox.question
    original_restore = PdfReaderWindow._restore_session
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard)
    PdfReaderWindow._restore_session = lambda self, force=False: None
    PdfReaderWindow._do_restore_session = lambda self: None
    win = PdfReaderWindow()
    win.resize(1400, 900)
    win.show()
    qapp.processEvents()
    paths = [
        make_pdf(pages=1, label="a"),
        make_pdf(pages=1, label="medium-document-name"),
        make_pdf(
            pages=1,
            label="a-very-long-document-name-that-should-fit-or-elide-gracefully",
        ),
    ]
    for path in paths:
        win.open_pdf(str(path))
    win._relayout_tabs()
    qapp.processEvents()
    yield win, paths
    win.close()
    qapp.processEvents()
    QMessageBox.question = original_question
    PdfReaderWindow._restore_session = original_restore


def _full_width(bar, index):
    return max(
        bar.MIN_TAB_WIDTH,
        QFontMetrics(bar.font()).horizontalAdvance(bar.tabText(index))
        + bar.CLOSE_PADDING,
    )


def test_full_filenames_fit_when_space_is_available(sized_window, qapp):
    win, _paths = sized_window
    bar = win.tab_bar
    available = bar._available_width
    full = [_full_width(bar, i) for i in range(bar.count())]
    assert sum(full) <= available

    widths = [bar.tabRect(i).width() for i in range(bar.count())]
    assert widths == full
    # A short name is not stretched across the whole strip.
    assert widths[0] < bar.width()


def test_active_tab_keeps_priority_when_space_is_tight(sized_window, qapp):
    win, _paths = sized_window
    bar = win.tab_bar
    win.resize(640, 900)
    qapp.processEvents()
    win._relayout_tabs()
    qapp.processEvents()

    widths = [bar.tabRect(i).width() for i in range(bar.count())]
    assert all(width >= bar.MIN_TAB_WIDTH for width in widths)
    active = bar.currentIndex()
    assert widths[active] >= bar.MIN_TAB_WIDTH
    # If the active tab's full width and the minimums fit, it keeps full width.
    full_active = _full_width(bar, active)
    if bar._available_width - full_active >= bar.MIN_TAB_WIDTH * (bar.count() - 1):
        assert widths[active] == full_active


def test_resizing_wider_restores_full_names(sized_window, qapp):
    win, _paths = sized_window
    bar = win.tab_bar
    win.resize(560, 900)
    qapp.processEvents()
    win._relayout_tabs()
    qapp.processEvents()
    narrow = [bar.tabRect(i).width() for i in range(bar.count())]

    win.resize(1500, 900)
    qapp.processEvents()
    win._relayout_tabs()
    qapp.processEvents()
    wide = [bar.tabRect(i).width() for i in range(bar.count())]

    assert wide == [_full_width(bar, i) for i in range(bar.count())]
    assert all(w >= n for w, n in zip(wide, narrow))


def test_tooltips_keep_the_full_path(sized_window):
    win, paths = sized_window
    tips = [
        win.tab_bar.tabToolTip(i) for i in range(win.tab_bar.count())
    ]
    for path in paths:
        assert any(str(path) in tip for tip in tips)


def test_closing_a_tab_reflows_and_keeps_adjacent_state(sized_window, qapp):
    win, _paths = sized_window
    before = win.tab_bar.count()
    active = win.current_tab_id
    win._close_tab(active)
    qapp.processEvents()
    win._relayout_tabs()
    qapp.processEvents()
    assert win.tab_bar.count() == before - 1
    assert win.current_tab_id is not None
    assert win.document is not None and not win.document.is_closed
    for tab in win.tabs.values():
        assert tab.document is None or not tab.document.is_closed


def _bare_window(qapp, monkeypatch):
    from main import PdfReaderWindow

    monkeypatch.setattr(
        PdfReaderWindow, "_restore_session", lambda self, force=False: None
    )
    monkeypatch.setattr(PdfReaderWindow, "_do_restore_session", lambda self: None)
    win = PdfReaderWindow()
    win.show()
    qapp.processEvents()
    return win


def test_many_tabs_shrink_and_prioritize_active(qapp, make_pdf, monkeypatch):
    win = _bare_window(qapp, monkeypatch)
    win.resize(1400, 900)
    qapp.processEvents()
    paths = [
        make_pdf(pages=1, label=f"very-long-document-name-{index}")
        for index in range(8)
    ]
    for path in paths:
        win.open_pdf(str(path))
    win._relayout_tabs()
    qapp.processEvents()

    # Resize after the tabs exist: this is the path that previously kept a
    # stale QTabBar size cache and ignored active-tab priority.
    win.resize(900, 900)
    qapp.processEvents()
    win._relayout_tabs()
    qapp.processEvents()

    bar = win.tab_bar
    full = [_full_width(bar, i) for i in range(bar.count())]
    widths = [bar.tabRect(i).width() for i in range(bar.count())]
    assert sum(full) > bar._available_width
    assert all(width >= bar.MIN_TAB_WIDTH for width in widths)
    assert sum(widths) <= bar._available_width + 4
    active = bar.currentIndex()
    inactive = [widths[i] for i in range(len(widths)) if i != active]
    assert widths[active] > bar.MIN_TAB_WIDTH
    assert widths[active] >= max(inactive)
    expected_active = min(
        full[active],
        max(
            bar.MIN_TAB_WIDTH,
            bar._available_width - bar.MIN_TAB_WIDTH * (len(widths) - 1),
        ),
    )
    assert widths[active] == expected_active
    assert any(widths[i] < full[i] for i in range(len(widths)) if i != active)
    win.close()
    qapp.processEvents()


def test_overflow_keeps_readable_minimums(qapp, make_pdf, monkeypatch):
    win = _bare_window(qapp, monkeypatch)
    win.resize(900, 900)
    qapp.processEvents()
    paths = [
        make_pdf(pages=1, label=f"overflow-document-{index}")
        for index in range(12)
    ]
    for path in paths:
        win.open_pdf(str(path))
    win._relayout_tabs()
    qapp.processEvents()

    bar = win.tab_bar
    widths = [bar.tabRect(i).width() for i in range(bar.count())]
    assert bar.count() == 12
    assert all(width >= bar.MIN_TAB_WIDTH for width in widths)
    assert sum(widths) > bar.width()
    assert bar.usesScrollButtons() is True
    win.close()
    qapp.processEvents()
