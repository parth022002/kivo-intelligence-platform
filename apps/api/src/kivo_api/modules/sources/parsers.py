"""Isolated document parsers for PDF, DOCX, and PPTX preserving source coordinates.

Implements KIV-SRC-005, ADR-0006 (text-layer only in R1; OCR disabled).
- Preserves page numbers (PDF), section headings & table indices (DOCX),
  and slide numbers + speaker notes (PPTX).
- Never executes embedded scripts, macros, or external DTD/entity fetches.
- Produces honest extraction quality scores and `LOW_TEXT_LAYER_NEEDS_OCR` warnings
  for scanned/image-only pages.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Any

from kivo_api.core.config import settings

PARSER_VERSION = "kivo-parser-v1.1"
MIN_PAGE_TEXT_CHARS = 40
MIN_OCR_TEXT_CHARS = 10
TARGET_CHUNK_CHARS = 900
OVERLAP_CHARS = 120
OCR_RENDER_DPI = 200

_ocr_engine: Any = None


def _get_ocr_engine() -> Any:
    """Lazily initialize the local open-source RapidOCR ONNX engine."""
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr_engine = RapidOCR()
    return _ocr_engine


def _ocr_pdf_page(page: Any) -> str:
    """Render a scanned/image-only PDF page and extract text locally via RapidOCR."""
    pixmap = page.get_pixmap(dpi=OCR_RENDER_DPI)
    img_bytes = pixmap.tobytes("png")
    engine = _get_ocr_engine()
    result, _elapsed = engine(img_bytes)
    if not result:
        return ""
    lines = [str(item[1]).strip() for item in result if len(item) >= 2 and str(item[1]).strip()]
    return "\n".join(lines).strip()


@dataclass
class ExtractedSegment:
    ordinal: int
    segment_type: str  # PARAGRAPH | HEADING | TABLE | SLIDE
    content: str
    page_number: int | None = None
    slide_number: int | None = None
    section_path: str | None = None
    table_index: int | None = None
    char_start: int | None = None
    char_end: int | None = None
    extraction_quality: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def token_estimate(self) -> int:
        return max(1, len(self.content.split()))


@dataclass
class ParseResult:
    segments: list[ExtractedSegment]
    page_count: int
    status: str  # ready | partial | failed | quarantined
    quality_score: float
    warnings: list[dict[str, Any]]
    parser_version: str = PARSER_VERSION


class DocumentParseError(Exception):
    def __init__(self, code: str, message: str, quarantined: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.quarantined = quarantined


def _split_long_text(text: str, max_chars: int = TARGET_CHUNK_CHARS) -> list[tuple[int, int, str]]:
    """Split text on paragraph/sentence boundaries preserving character offsets."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [(0, len(cleaned), cleaned)]

    chunks: list[tuple[int, int, str]] = []
    start = 0
    while start < len(cleaned):
        end = min(start + max_chars, len(cleaned))
        if end < len(cleaned):
            # Prefer breaking at newline or sentence boundary
            boundary = max(
                cleaned.rfind("\n\n", start, end),
                cleaned.rfind(". ", start, end),
                cleaned.rfind("\n", start, end),
            )
            if boundary > start + (max_chars // 3):
                end = boundary + 1
        snippet = cleaned[start:end].strip()
        if snippet:
            chunks.append((start, end, snippet))
        if end >= len(cleaned):
            break
        start = max(end - OVERLAP_CHARS, start + 1)
    return chunks


def parse_pdf_bytes(data: bytes) -> ParseResult:
    import pymupdf as fitz  # PyMuPDF

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise DocumentParseError(
            "CORRUPTED_PDF", "Unable to open PDF document; file may be malformed.", quarantined=True
        ) from exc

    try:
        if doc.needs_pass or doc.is_encrypted:
            raise DocumentParseError(
                "PASSWORD_PROTECTED_PDF",
                "Password-protected or encrypted PDFs cannot be processed automatically.",
                quarantined=True,
            )

        page_count = doc.page_count
        if page_count > settings.max_document_pages:
            raise DocumentParseError(
                "PAGE_LIMIT_EXCEEDED",
                f"PDF has {page_count} pages, exceeding the Release 1 limit of {settings.max_document_pages}.",
            )

        segments: list[ExtractedSegment] = []
        warnings: list[dict[str, Any]] = []
        low_text_pages = 0
        ordinal = 0

        for page_idx in range(page_count):
            page = doc.load_page(page_idx)
            page_num = page_idx + 1
            raw_text = page.get_text("text") or ""
            stripped = raw_text.strip()
            used_ocr = False

            if len(stripped) < MIN_PAGE_TEXT_CHARS and settings.ocr_enabled:
                try:
                    ocr_text = _ocr_pdf_page(page)
                except Exception as exc:
                    warnings.append(
                        {
                            "code": "OCR_FAILED",
                            "page": page_num,
                            "message": f"OCR failed on page {page_num} ({type(exc).__name__}).",
                        }
                    )
                    ocr_text = ""
                if len(ocr_text) >= MIN_OCR_TEXT_CHARS:
                    stripped = ocr_text
                    used_ocr = True
                    warnings.append(
                        {
                            "code": "OCR_APPLIED",
                            "page": page_num,
                            "message": f"Page {page_num} had little selectable text; text was extracted via local RapidOCR (verify numbers/terms).",
                        }
                    )

            if not used_ocr and len(stripped) < MIN_PAGE_TEXT_CHARS:
                low_text_pages += 1
                warnings.append(
                    {
                        "code": "LOW_TEXT_LAYER_NEEDS_OCR",
                        "page": page_num,
                        "message": (
                            f"Page {page_num} contains little or no readable text even after OCR."
                            if settings.ocr_enabled
                            else f"Page {page_num} contains little or no selectable text. OCR is disabled."
                        ),
                    }
                )
                if not stripped:
                    continue

            for c_start, c_end, chunk_text in _split_long_text(stripped):
                ordinal += 1
                if used_ocr:
                    page_quality = 0.80
                elif len(stripped) >= MIN_PAGE_TEXT_CHARS:
                    page_quality = 1.0
                else:
                    page_quality = 0.35
                segments.append(
                    ExtractedSegment(
                        ordinal=ordinal,
                        segment_type="PARAGRAPH",
                        content=chunk_text,
                        page_number=page_num,
                        char_start=c_start,
                        char_end=c_end,
                        extraction_quality=page_quality,
                        metadata={"ocr": True} if used_ocr else {},
                    )
                )

        if page_count == 0 or not segments:
            return ParseResult(
                segments=[],
                page_count=page_count,
                status="partial" if low_text_pages > 0 else "failed",
                quality_score=0.0,
                warnings=warnings
                or [{"code": "NO_TEXT_EXTRACTED", "message": "No readable text found in PDF."}],
            )

        quality = round(max(0.0, (page_count - low_text_pages) / page_count), 3)
        status = "partial" if low_text_pages > 0 else "ready"
        return ParseResult(
            segments=segments,
            page_count=page_count,
            status=status,
            quality_score=quality,
            warnings=warnings,
        )
    finally:
        doc.close()


def parse_docx_bytes(data: bytes) -> ParseResult:
    from docx import Document

    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        raise DocumentParseError(
            "CORRUPTED_DOCX", "Unable to read DOCX file; document may be malformed.", quarantined=True
        ) from exc

    segments: list[ExtractedSegment] = []
    warnings: list[dict[str, Any]] = []
    section_stack: list[str] = []
    ordinal = 0
    approx_page = 1
    running_chars = 0

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style_name = (para.style.name if para.style else "") or ""
        if style_name.lower().startswith("heading"):
            level_str = style_name.split()[-1] if style_name.split()[-1].isdigit() else "1"
            level = max(1, min(6, int(level_str)))
            section_stack = section_stack[: level - 1]
            section_stack.append(text[:120])
            ordinal += 1
            segments.append(
                ExtractedSegment(
                    ordinal=ordinal,
                    segment_type="HEADING",
                    content=text,
                    page_number=approx_page,
                    section_path=" > ".join(section_stack),
                    extraction_quality=1.0,
                )
            )
            continue

        current_path = " > ".join(section_stack) if section_stack else None
        for c_start, c_end, chunk_text in _split_long_text(text):
            ordinal += 1
            segments.append(
                ExtractedSegment(
                    ordinal=ordinal,
                    segment_type="PARAGRAPH",
                    content=chunk_text,
                    page_number=approx_page,
                    section_path=current_path,
                    char_start=c_start,
                    char_end=c_end,
                    extraction_quality=1.0,
                )
            )
        running_chars += len(text)
        approx_page = 1 + (running_chars // 2600)

    # Extract tables cleanly as pipe-delimited markdown rows
    for t_idx, table in enumerate(doc.tables, start=1):
        rows_text: list[str] = []
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            if any(cells):
                rows_text.append(" | ".join(cells))
        if rows_text:
            table_str = "\n".join(rows_text)
            for c_start, c_end, chunk_text in _split_long_text(table_str, max_chars=1200):
                ordinal += 1
                segments.append(
                    ExtractedSegment(
                        ordinal=ordinal,
                        segment_type="TABLE",
                        content=chunk_text,
                        section_path=" > ".join(section_stack) if section_stack else None,
                        table_index=t_idx,
                        char_start=c_start,
                        char_end=c_end,
                        extraction_quality=0.95,
                    )
                )

    if not segments:
        warnings.append(
            {"code": "NO_TEXT_EXTRACTED", "message": "No readable text or tables found in DOCX."}
        )
        return ParseResult(
            segments=[], page_count=approx_page, status="failed", quality_score=0.0, warnings=warnings
        )

    return ParseResult(
        segments=segments,
        page_count=approx_page,
        status="ready",
        quality_score=1.0,
        warnings=warnings,
    )


def parse_pptx_bytes(data: bytes) -> ParseResult:
    from pptx import Presentation

    try:
        prs = Presentation(io.BytesIO(data))
    except Exception as exc:
        raise DocumentParseError(
            "CORRUPTED_PPTX", "Unable to read PPTX file; presentation may be malformed.", quarantined=True
        ) from exc

    slide_count = len(prs.slides)
    if slide_count > settings.max_presentation_slides:
        raise DocumentParseError(
            "SLIDE_LIMIT_EXCEEDED",
            f"Presentation has {slide_count} slides, exceeding the Release 1 limit of {settings.max_presentation_slides}.",
        )

    segments: list[ExtractedSegment] = []
    warnings: list[dict[str, Any]] = []
    empty_slides = 0
    ordinal = 0

    for idx, slide in enumerate(prs.slides, start=1):
        parts: list[str] = []
        slide_title: str | None = None
        for shape in slide.shapes:
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                if txt:
                    if slide_title is None and shape == getattr(slide.shapes, "title", None):
                        slide_title = txt[:140]
                    parts.append(txt)
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))

        # Include speaker notes if present (clearly tagged as slide notes)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append(f"[Speaker notes]: {notes}")

        combined = "\n".join(parts).strip()
        if not combined:
            empty_slides += 1
            warnings.append(
                {
                    "code": "EMPTY_SLIDE_TEXT",
                    "slide": idx,
                    "message": f"Slide {idx} contains no selectable text (may be image-only).",
                }
            )
            continue

        for c_start, c_end, chunk_text in _split_long_text(combined):
            ordinal += 1
            segments.append(
                ExtractedSegment(
                    ordinal=ordinal,
                    segment_type="SLIDE",
                    content=chunk_text,
                    slide_number=idx,
                    section_path=slide_title,
                    char_start=c_start,
                    char_end=c_end,
                    extraction_quality=1.0,
                )
            )

    if slide_count == 0 or not segments:
        return ParseResult(
            segments=[],
            page_count=slide_count,
            status="partial" if empty_slides > 0 else "failed",
            quality_score=0.0,
            warnings=warnings or [{"code": "NO_TEXT_EXTRACTED", "message": "No readable text found in PPTX."}],
        )

    quality = round(max(0.0, (slide_count - empty_slides) / slide_count), 3)
    return ParseResult(
        segments=segments,
        page_count=slide_count,
        status="partial" if empty_slides > 0 else "ready",
        quality_score=quality,
        warnings=warnings,
    )


def parse_document(*, data: bytes, source_type: str) -> ParseResult:
    if source_type == "pdf":
        return parse_pdf_bytes(data)
    if source_type == "docx":
        return parse_docx_bytes(data)
    if source_type == "pptx":
        return parse_pptx_bytes(data)
    raise DocumentParseError("UNSUPPORTED_FILE_TYPE", f"Unsupported source type: {source_type}")
