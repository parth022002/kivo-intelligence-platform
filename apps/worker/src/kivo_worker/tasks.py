"""Celery ingestion task implementing signed payload verification & idempotent processing.

Per KSS-014 & ADR-0005:
- Verifies HMAC-SHA256 signature on every dispatched task envelope.
- Reloads authoritative job & source records from PostgreSQL (never trusts queue payload alone).
- Runs isolated format-specific parsing & writes coordinate-preserving segments.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from celery import shared_task
from kivo_api.core.database import AsyncSessionLocal, engine, set_rls_context
from kivo_api.core.queue import verify_job_payload
from kivo_api.core.storage import get_storage
from kivo_api.models.sources import IngestionJob, Source, SourceSegment, SourceVersion
from kivo_api.modules.sources.parsers import DocumentParseError, parse_document
from kivo_api.modules.sources.validators import (
    UploadValidationError,
    validate_file_content,
)
from sqlalchemy import select


async def _run_ingestion_job(job_id: UUID) -> dict[str, Any]:
    async with AsyncSessionLocal() as session:
        await set_rls_context(session, service_role="worker")
        job = (
            await session.execute(select(IngestionJob).where(IngestionJob.id == job_id))
        ).scalar_one_or_none()
        if job is None:
            return {"status": "missing_job", "job_id": str(job_id)}
        if job.status in {"READY", "PARTIAL", "CANCELLED"}:
            return {"status": job.status, "idempotent": True, "job_id": str(job_id)}

        src = (
            await session.execute(select(Source).where(Source.id == job.source_id))
        ).scalar_one_or_none()
        ver = (
            await session.execute(
                select(SourceVersion).where(SourceVersion.id == job.source_version_id)
            )
        ).scalar_one_or_none()
        if src is None or ver is None or src.status in {"deleted", "deleting"}:
            job.status = "CANCELLED"
            job.stage = "cancelled"
            await session.commit()
            return {"status": "CANCELLED", "job_id": str(job_id)}

        job.status = "PROCESSING"
        job.stage = "downloading"
        job.attempts += 1
        job.started_at = datetime.now(UTC)
        src.status = "processing"
        await session.commit()

        try:
            raw_bytes = get_storage().get_object_bytes(object_key=ver.object_key)
            validate_file_content(data=raw_bytes, source_type=src.source_type)

            job.stage = "parsing"
            await session.commit()
            parsed = parse_document(data=raw_bytes, source_type=src.source_type)

            job.stage = "indexing"
            for seg in parsed.segments:
                session.add(
                    SourceSegment(
                        workspace_id=src.workspace_id,
                        source_id=src.id,
                        source_version_id=ver.id,
                        ordinal=seg.ordinal,
                        segment_type=seg.segment_type,
                        content=seg.content,
                        token_count=seg.token_estimate,
                        page_number=seg.page_number,
                        slide_number=seg.slide_number,
                        section_path=seg.section_path,
                        table_index=seg.table_index,
                        char_start=seg.char_start,
                        char_end=seg.char_end,
                        extraction_quality=seg.extraction_quality,
                        metadata_json=seg.metadata,
                    )
                )
            src.status = parsed.status
            ver.extraction_status = parsed.status
            ver.extraction_quality = parsed.quality_score
            ver.page_count = parsed.page_count
            ver.parser_version = parsed.parser_version
            ver.warnings_json = parsed.warnings
            job.status = "READY" if parsed.status == "ready" else parsed.status.upper()
            job.stage = "completed"
            job.warnings_json = parsed.warnings
            job.completed_at = datetime.now(UTC)
            await session.commit()
            return {"status": job.status, "segments": len(parsed.segments), "job_id": str(job_id)}
        except (UploadValidationError, DocumentParseError) as exc:
            code = getattr(exc, "code", "INGESTION_ERROR")
            msg = getattr(exc, "message", str(exc))
            quarantined = getattr(exc, "quarantined", isinstance(exc, UploadValidationError))
            src.status = "quarantined" if quarantined else "failed"
            ver.extraction_status = src.status
            ver.warnings_json = [{"code": code, "message": msg}]
            job.status = "FAILED"
            job.stage = "failed"
            job.error_code = code
            job.error_message = msg
            job.completed_at = datetime.now(UTC)
            await session.commit()
            return {"status": "FAILED", "error_code": code, "job_id": str(job_id)}


async def _run_ingestion_job_and_cleanup(job_id: UUID) -> dict[str, Any]:
    try:
        return await _run_ingestion_job(job_id)
    finally:
        # Avoid reusing pooled asyncpg connections across separate asyncio.run() loops
        await engine.dispose()


@shared_task(name="kivo.ingestion.process_knowledge_item", bind=True, max_retries=3)
def process_knowledge_item(self, signed_envelope: dict[str, Any]) -> dict[str, Any]:
    payload = verify_job_payload(signed_envelope)
    job_id = UUID(str(payload["job_id"]))
    return asyncio.run(_run_ingestion_job_and_cleanup(job_id))
