"""Native file-dialog regression tests."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox


def _make_window(qapp, make_pdf):
    from main import PdfReaderWindow

    original_question = QMessageBox.question
    original_restore = PdfReaderWindow._restore_session
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard)
    PdfReaderWindow._restore_session = lambda self, force=False: None
    PdfReaderWindow._do_restore_session = lambda self: None
    win = PdfReaderWindow()
    win.show()
    qapp.processEvents()
    return win, original_question, original_restore


def test_open_pdf_uses_static_native_dialog(qapp, make_pdf, monkeypatch):
    from PySide6.QtWidgets import QMessageBox as _Box

    from main import PdfReaderWindow as _Window

    win, original_question, original_restore = _make_window(qapp, make_pdf)
    try:
        path = make_pdf(pages=1, label="dialog")
        calls = []

        def fake_get_open_file_name(parent, title, start_dir, filters):
            calls.append((title, start_dir, filters))
            return str(path), filters

        monkeypatch.setattr(
            QFileDialog, "getOpenFileName", staticmethod(fake_get_open_file_name)
        )
        win.open_pdf()
        qapp.processEvents()
        assert calls and calls[0][0] == "Open PDF"
        assert "PDF Files (*.pdf)" in calls[0][2]
        assert len(win.tabs) == 1
        assert list(win.tabs.values())[0].path == str(path)
    finally:
        win.close()
        qapp.processEvents()
        _Box.question = original_question
        _Window._restore_session = original_restore


def test_no_non_native_dialog_option_in_source():
    root = Path(__file__).resolve().parents[1]
    for relative in ("main.py", "pdfreader_lib/edit_gui.py"):
        text = (root / relative).read_text(encoding="utf-8")
        assert "DontUseNativeDialog" not in text


def test_file_operations_use_static_native_methods():
    root = Path(__file__).resolve().parents[1]
    text = (root / "main.py").read_text(encoding="utf-8")
    for method in (
        "QFileDialog.getOpenFileName",
        "QFileDialog.getOpenFileNames",
        "QFileDialog.getSaveFileName",
        "QFileDialog.getExistingDirectory",
    ):
        assert method in text


def test_open_pdf_activates_window_before_showing_picker(
    qapp, make_pdf, monkeypatch
):
    win, original_question, original_restore = _make_window(qapp, make_pdf)
    try:
        calls = []
        win.raise_ = lambda: calls.append("raise")
        win.activateWindow = lambda: calls.append("activate")
        monkeypatch.setattr(
            QFileDialog,
            "getOpenFileName",
            staticmethod(lambda *a, **k: ("", "")),
        )
        win.open_pdf()
        assert calls == ["raise", "activate"]
    finally:
        win.close()
        qapp.processEvents()
        from PySide6.QtWidgets import QMessageBox as _Box
        from main import PdfReaderWindow as _Window

        _Box.question = original_question
        _Window._restore_session = original_restore
