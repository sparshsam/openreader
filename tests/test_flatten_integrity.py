"""Flattened-export integrity and password-safety tests."""

from __future__ import annotations

import hashlib
import io

import fitz
import pytest
from PIL import Image

from pdfreader_lib import edit_objects as eo
from pdfreader_lib import form_fields as ff


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGBA", (40, 30), (200, 30, 60, 255)).save(buffer, "PNG")
    return buffer.getvalue()


def test_flatten_strips_openreader_metadata_and_preserves_structure(tmp_path):
    source = tmp_path / "edit.pdf"
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 72), "Existing page content", fontsize=14)
    eo.add_object(
        doc,
        eo.EditObject(
            oid="text-1",
            kind=eo.TEXT_KIND,
            page_index=0,
            rect=(72, 120, 420, 180),
            text="OpenReader audit text",
        ),
    )
    eo.add_object(
        doc,
        eo.EditObject(
            oid="image-1",
            kind=eo.IMAGE_KIND,
            page_index=0,
            rect=(72, 210, 220, 300),
            image_png=_png(),
        ),
    )
    doc.set_toc([[1, "Section", 1]])
    doc.set_metadata({"title": "Flatten Test"})
    page.insert_link(
        {
            "kind": fitz.LINK_GOTO,
            "from": fitz.Rect(72, 330, 220, 350),
            "page": 0,
            "to": fitz.Point(0, 0),
        }
    )
    eo.save_document(doc, source)
    doc.close()
    before = hashlib.sha256(source.read_bytes()).hexdigest()

    flat = tmp_path / "flat.pdf"
    with fitz.open(source) as opened:
        eo.export_flattened(opened, flat)

    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    flattened = fitz.open(flat)
    try:
        assert eo.list_objects(flattened) == []
        for xref in range(1, flattened.xref_length()):
            assert eo.get_object_meta(flattened, xref) is None
        assert "OpenReader audit text" in flattened[0].get_text()
        assert len(flattened[0].get_images()) >= 1
        assert flattened.metadata.get("title") == "Flatten Test"
        assert len(flattened.get_toc()) == 1
        assert len(flattened[0].get_links()) == 1
    finally:
        flattened.close()


def test_flatten_masks_password_fields_and_removes_plaintext(tmp_path):
    source = tmp_path / "password.pdf"
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    widget = fitz.Widget()
    widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
    widget.field_name = "pin"
    widget.rect = fitz.Rect(72, 72, 280, 100)
    widget.field_flags = 0x2000  # password flag
    page.add_widget(widget)

    field = ff.field_by_name(ff.build_field_index(doc), "pin")
    assert ff.set_field_value(doc, field, "S3CRET-9271") is True
    eo.save_document(doc, source)
    doc.close()

    with fitz.open(source) as opened:
        saved_field = ff.field_by_name(ff.build_field_index(opened), "pin")
        assert ff.get_field_value(opened, saved_field) == "S3CRET-9271"
        flat = tmp_path / "password-flat.pdf"
        eo.export_flattened(opened, flat)

    flattened = fitz.open(flat)
    try:
        assert ff.build_field_index(flattened) == []
        assert "S3CRET-9271" not in "\n".join(
            page.get_text() for page in flattened
        )
        for xref in range(1, flattened.xref_length()):
            try:
                data = flattened.xref_stream(xref) or b""
            except Exception:
                data = b""
            assert b"S3CRET-9271" not in data
            try:
                obj = flattened.xref_object(xref, compressed=True) or ""
            except Exception:
                obj = ""
            assert "S3CRET-9271" not in obj
        assert "****" in flattened[0].get_text()
    finally:
        flattened.close()


def test_flatten_refuses_to_overwrite_the_source(tmp_path):
    source = tmp_path / "source.pdf"
    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Content", fontsize=12)
    doc.save(str(source))
    doc.close()
    with fitz.open(source) as opened:
        with pytest.raises(ValueError):
            eo.export_flattened(opened, source)
