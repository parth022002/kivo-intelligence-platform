# ADR-0006: Release 1 Upload Limits & OCR Scope (ADR-007, ADR-009)

- **Date:** 2026-12-20
- **Status:** Accepted by owner

## Decision
- **Supported R1 formats:** Text-layer PDF (`.pdf`), Word OpenXML (`.docx`), PowerPoint OpenXML (`.pptx`).
- **Limits:** 25 MB max file size, 150 max PDF pages, 100 max PPTX slides, 50 files per workspace, 3 concurrent jobs per workspace.
- **Validation:** Extension + declared MIME + magic-byte signature + SHA-256 checksum + ZIP bomb expansion ratio cap (max 10× / 100 MB uncompressed) + hardened XML parsing (no XXE/DTD/macros) + opaque server-side object keys.
- **OCR:** Disabled in R1 (`OCR_ENABLED=false`). PDF pages with insufficient extracted text are explicitly flagged with `PARTIAL` status and a `LOW_TEXT_LAYER_NEEDS_OCR` warning so users are never silently misled.
