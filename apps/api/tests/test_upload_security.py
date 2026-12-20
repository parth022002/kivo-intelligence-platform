"""Upload validation, malware/macro defense & real PDF/DOCX/PPTX parsing tests (AT-02..AT-04, SEC-T04)."""

from __future__ import annotations

import io
import zipfile

import pymupdf as fitz
import pytest
from docx import Document
from pptx import Presentation

from kivo_api.modules.sources.parsers import parse_document
from kivo_api.modules.sources.validators import (
    UploadValidationError,
    sanitize_filename,
    validate_file_content,
    validate_upload_intent,
)


def _make_sample_pdf(text: str, *, empty_page: bool = False) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    if empty_page:
        doc.new_page()
    data = doc.tobytes()
    doc.close()
    return data


def _make_sample_docx() -> bytes:
    doc = Document()
    doc.add_heading("Capital Budgeting", level=1)
    doc.add_paragraph("Net Present Value (NPV) discounts expected future cash flows back to present value.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Metric"
    table.cell(0, 1).text = "Decision Rule"
    table.cell(1, 0).text = "NPV"
    table.cell(1, 1).text = "Accept if NPV > 0"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_sample_pptx() -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Weighted Average Cost of Capital"
    slide.placeholders[1].text = "WACC blends cost of equity and after-tax cost of debt."
    slide.notes_slide.notes_text_frame.text = "Discuss tax shield benefits."
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_filename_sanitization_blocks_traversal() -> None:
    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    with pytest.raises(UploadValidationError):
        sanitize_filename("..")
    with pytest.raises(UploadValidationError):
        sanitize_filename("bad..name.pdf")


def test_upload_intent_rejects_bad_types_and_missing_rights() -> None:
    with pytest.raises(UploadValidationError) as exc:
        validate_upload_intent(
            file_name="notes.pdf",
            mime_type="application/pdf",
            size_bytes=1024,
            rights_confirmation=False,
        )
    assert exc.value.code == "RIGHTS_CONFIRMATION_REQUIRED"

    with pytest.raises(UploadValidationError) as exc2:
        validate_upload_intent(
            file_name="malware.exe",
            mime_type="application/octet-stream",
            size_bytes=1024,
            rights_confirmation=True,
        )
    assert exc2.value.code == "UNSUPPORTED_FILE_TYPE"

    with pytest.raises(UploadValidationError) as exc3:
        validate_upload_intent(
            file_name="fake.pdf",
            mime_type="text/html",
            size_bytes=1024,
            rights_confirmation=True,
        )
    assert exc3.value.code == "MIME_TYPE_MISMATCH"


def test_content_validator_blocks_spoofed_pdf_and_macros() -> None:
    with pytest.raises(UploadValidationError) as exc:
        validate_file_content(data=b"<html>not a pdf</html>", source_type="pdf")
    assert exc.value.code == "INVALID_FILE_SIGNATURE"

    # Fake DOCX containing vbaProject.bin macro
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", "<w:document/>")
        zf.writestr("word/vbaProject.bin", b"macro-payload")
    with pytest.raises(UploadValidationError) as exc2:
        validate_file_content(data=buf.getvalue(), source_type="docx")
    assert exc2.value.code == "MACROS_NOT_ALLOWED"


def test_parsers_extract_coordinates_and_flag_scanned_pages() -> None:
    # PDF with 1 text page + 1 empty scanned-like page -> PARTIAL + LOW_TEXT_LAYER_NEEDS_OCR
    pdf_bytes = _make_sample_pdf(
        "Time value of money explains why a rupee today is worth more than a rupee tomorrow.",
        empty_page=True,
    )
    validate_file_content(data=pdf_bytes, source_type="pdf")
    pdf_res = parse_document(data=pdf_bytes, source_type="pdf")
    assert pdf_res.status == "partial"
    assert pdf_res.page_count == 2
    assert any(w["code"] == "LOW_TEXT_LAYER_NEEDS_OCR" for w in pdf_res.warnings)
    assert pdf_res.segments[0].page_number == 1

    # DOCX with heading, paragraph, and table
    docx_bytes = _make_sample_docx()
    validate_file_content(data=docx_bytes, source_type="docx")
    docx_res = parse_document(data=docx_bytes, source_type="docx")
    assert docx_res.status == "ready"
    types = {s.segment_type for s in docx_res.segments}
    assert {"HEADING", "PARAGRAPH", "TABLE"} <= types
    assert any(s.section_path == "Capital Budgeting" for s in docx_res.segments)

    # PPTX with slide title, content, and speaker notes
    pptx_bytes = _make_sample_pptx()
    validate_file_content(data=pptx_bytes, source_type="pptx")
    pptx_res = parse_document(data=pptx_bytes, source_type="pptx")
    assert pptx_res.status == "ready"
    assert pptx_res.segments[0].slide_number == 1
    assert "Speaker notes" in pptx_res.segments[0].content


def test_scanned_image_only_pdf_uses_local_ocr() -> None:
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1400, 320), color="white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 48)
    except OSError:
        font = ImageFont.load_default()
    draw.text((40, 110), "KIVO OCR TEST: Discounted cash flow value", fill="black", font=font)
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    doc = fitz.open()
    page = doc.new_page(width=700, height=200)
    page.insert_image(page.rect, stream=img_buf.getvalue())
    assert page.get_text("text").strip() == ""  # confirm zero text layer
    scanned_pdf = doc.tobytes()
    doc.close()

    res = parse_document(data=scanned_pdf, source_type="pdf")
    assert res.status == "ready"
    assert res.page_count == 1
    assert any(w["code"] == "OCR_APPLIED" for w in res.warnings)
    combined = " ".join(s.content for s in res.segments).lower()
    assert "discounted" in combined or "cash" in combined
    assert res.segments[0].metadata.get("ocr") is True
    assert res.segments[0].extraction_quality == 0.80
