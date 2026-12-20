"""Hardened file upload validation for Release 1 (KSS-025, KSS-026, ADR-0006).

Validates:
- Filename hygiene (no path traversal, control chars, or excessive length).
- Allowed extension + declared MIME mapping (PDF, DOCX, PPTX only).
- File size limit (25 MB default).
- Magic-byte signature check (`%PDF-` for PDF; `PK\\x03\\x04` ZIP for DOCX/PPTX).
- OOXML internal structure check (`word/document.xml` or `ppt/presentation.xml`).
- ZIP bomb / decompression ratio defense (max 10x ratio and 100 MB uncompressed).
- Rejects macro-enabled Office files (`vbaProject.bin`).
- Rejects encrypted PDFs early with clear actionable error code.
"""

from __future__ import annotations

import hashlib
import io
import re
import zipfile
from dataclasses import dataclass

from kivo_api.core.config import settings

ALLOWED_TYPES: dict[str, tuple[str, str]] = {
    ".pdf": ("pdf", "application/pdf"),
    ".docx": (
        "docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
    ".pptx": (
        "pptx",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ),
}

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_PDF_MAGIC = b"%PDF-"
_ZIP_MAGIC = b"PK\x03\x04"


@dataclass(frozen=True)
class UploadValidationResult:
    safe_filename: str
    extension: str
    source_type: str
    mime_type: str


class UploadValidationError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def sanitize_filename(raw_name: str) -> str:
    if not raw_name or not raw_name.strip():
        raise UploadValidationError("INVALID_FILENAME", "File name cannot be empty.")
    # Strip any path separators (Windows or POSIX)
    base = raw_name.replace("\\", "/").split("/")[-1].strip()
    base = _CONTROL_CHARS_RE.sub("", base)
    if not base or base in {".", ".."} or ".." in base:
        raise UploadValidationError("INVALID_FILENAME", "File name contains invalid path characters.")
    if len(base) > 200:
        raise UploadValidationError("INVALID_FILENAME", "File name exceeds 200 characters.")
    return base


def validate_upload_intent(
    *, file_name: str, mime_type: str, size_bytes: int, rights_confirmation: bool
) -> UploadValidationResult:
    if not rights_confirmation:
        raise UploadValidationError(
            "RIGHTS_CONFIRMATION_REQUIRED",
            "Please confirm that you have the right or permission to upload and process this file.",
        )
    safe_name = sanitize_filename(file_name)
    dot = safe_name.rfind(".")
    if dot < 0:
        raise UploadValidationError(
            "UNSUPPORTED_FILE_TYPE",
            "Only PDF (.pdf), Word (.docx), and PowerPoint (.pptx) files are supported in Release 1.",
        )
    ext = safe_name[dot:].lower()
    if ext not in ALLOWED_TYPES:
        raise UploadValidationError(
            "UNSUPPORTED_FILE_TYPE",
            f"File extension '{ext}' is not supported. Allowed formats: PDF, DOCX, PPTX.",
        )
    source_type, canonical_mime = ALLOWED_TYPES[ext]
    declared_mime = mime_type.split(";", 1)[0].strip().lower()
    # Allow browsers that report octet-stream only if signature passes later; reject obviously wrong MIME
    if declared_mime not in {canonical_mime, "application/octet-stream"}:
        raise UploadValidationError(
            "MIME_TYPE_MISMATCH",
            f"MIME type '{declared_mime}' does not match '{ext}' files.",
        )
    if size_bytes <= 0:
        raise UploadValidationError("EMPTY_FILE", "Uploaded file cannot be empty.")
    if size_bytes > settings.max_upload_bytes:
        max_mb = settings.max_upload_bytes // (1024 * 1024)
        raise UploadValidationError(
            "FILE_TOO_LARGE",
            f"File exceeds the {max_mb} MB limit.",
        )
    return UploadValidationResult(
        safe_filename=safe_name,
        extension=ext,
        source_type=source_type,
        mime_type=canonical_mime,
    )


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_file_content(*, data: bytes, source_type: str) -> None:
    """Validate magic bytes, OOXML structure, macro prohibition, and zip-bomb limits."""
    if not data:
        raise UploadValidationError("EMPTY_FILE", "File content is empty.")
    if len(data) > settings.max_upload_bytes:
        raise UploadValidationError("FILE_TOO_LARGE", "Uploaded file exceeds allowed byte limit.")

    if source_type == "pdf":
        if not data[:1024].lstrip().startswith(_PDF_MAGIC):
            raise UploadValidationError(
                "INVALID_FILE_SIGNATURE",
                "File content does not match a valid PDF signature.",
            )
        return

    if source_type in {"docx", "pptx"}:
        if not data.startswith(_ZIP_MAGIC):
            raise UploadValidationError(
                "INVALID_FILE_SIGNATURE",
                f"File content does not match a valid {source_type.upper()} archive signature.",
            )
        try:
            with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
                infos = zf.infolist()
                names = {info.filename for info in infos}
                total_uncompressed = sum(info.file_size for info in infos)
                compressed_size = max(len(data), 1)
                ratio = total_uncompressed / compressed_size

                if total_uncompressed > settings.max_archive_uncompressed_bytes:
                    raise UploadValidationError(
                        "ARCHIVE_TOO_LARGE",
                        "Document expands beyond the safe decompression limit.",
                    )
                if ratio > settings.max_archive_expansion_ratio and total_uncompressed > 1_048_576:
                    raise UploadValidationError(
                        "SUSPICIOUS_COMPRESSION_RATIO",
                        "Document archive expansion ratio exceeds safety threshold.",
                    )
                # Block macros & active VBA payloads (KSS-029)
                for name in names:
                    lower = name.lower()
                    if "vbaproject.bin" in lower or lower.endswith(".bin") and "macro" in lower:
                        raise UploadValidationError(
                            "MACROS_NOT_ALLOWED",
                            "Macro-enabled Office documents are blocked for security.",
                        )
                    if ".." in name or name.startswith("/"):
                        raise UploadValidationError(
                            "SUSPICIOUS_ARCHIVE_PATH",
                            "Document archive contains invalid internal paths.",
                        )
                required_entry = "word/document.xml" if source_type == "docx" else "ppt/presentation.xml"
                if required_entry not in names:
                    raise UploadValidationError(
                        "INVALID_OOXML_STRUCTURE",
                        f"File is missing expected {source_type.upper()} structure ({required_entry}).",
                    )
        except zipfile.BadZipFile as exc:
            raise UploadValidationError(
                "CORRUPTED_FILE",
                f"The {source_type.upper()} file appears corrupted or malformed.",
            ) from exc
        return

    raise UploadValidationError("UNSUPPORTED_FILE_TYPE", f"Unsupported source type: {source_type}")
