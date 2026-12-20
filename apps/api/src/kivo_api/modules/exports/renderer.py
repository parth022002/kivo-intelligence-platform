"""PDF & DOCX export renderers with citations and AI-assistance label (KIV-ART-002)."""

from __future__ import annotations

import io
from datetime import UTC, datetime


def render_markdown_to_pdf(
    *,
    title: str,
    markdown_body: str,
    references: list[str],
    is_ai_assisted: bool,
) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("KivoTitle", parent=styles["Heading1"], spaceAfter=8)
    meta_style = ParagraphStyle("KivoMeta", parent=styles["Italic"], fontSize=9, spaceAfter=12)
    body_style = ParagraphStyle("KivoBody", parent=styles["Normal"], fontSize=10.5, leading=15, spaceAfter=6)
    h2_style = ParagraphStyle("KivoH2", parent=styles["Heading2"], spaceBefore=12, spaceAfter=6)

    story = [Paragraph(_xml_escape(title), title_style)]
    disclosure = (
        f"Exported from Kivo Intelligence Platform on {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}"
    )
    if is_ai_assisted:
        disclosure += " · Includes AI-assisted content (verify cited sources before submission)."
    story.append(Paragraph(_xml_escape(disclosure), meta_style))

    for line in markdown_body.splitlines():
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 6))
        elif stripped.startswith("## "):
            story.append(Paragraph(_xml_escape(stripped[3:]), h2_style))
        elif stripped.startswith("# "):
            story.append(Paragraph(_xml_escape(stripped[2:]), title_style))
        else:
            story.append(Paragraph(_xml_escape(stripped), body_style))

    if references:
        story.append(Paragraph("References & Provenance", h2_style))
        for idx, ref in enumerate(references, start=1):
            story.append(Paragraph(_xml_escape(f"{idx}. {ref}"), body_style))

    doc.build(story)
    return buffer.getvalue()


def render_markdown_to_docx(
    *,
    title: str,
    markdown_body: str,
    references: list[str],
    is_ai_assisted: bool,
) -> bytes:
    from docx import Document

    doc = Document()
    doc.add_heading(title, level=1)
    note = f"Exported from Kivo Intelligence Platform on {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}."
    if is_ai_assisted:
        note += " Includes AI-assisted content — review cited sources before external use."
    p = doc.add_paragraph()
    run = p.add_run(note)
    run.italic = True

    for line in markdown_body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith(("- ", "* ")):
            doc.add_paragraph(stripped[2:], style="List Bullet")
        else:
            doc.add_paragraph(stripped)

    if references:
        doc.add_heading("References & Provenance", level=2)
        for ref in references:
            doc.add_paragraph(ref, style="List Number")

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
