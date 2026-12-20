"""Knowledge Vault, presigned uploads, ingestion jobs & hybrid search routes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.config import settings
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.core.storage import build_opaque_source_key, get_storage
from kivo_api.models.platform import DeletionRequest, DeletionTombstone
from kivo_api.models.sources import IngestionJob, Source, SourceSegment, SourceVersion
from kivo_api.modules.audit.service import record_audit_event
from kivo_api.modules.retrieval.service import retrieve_authorized_segments
from kivo_api.modules.sources.malware import scan_bytes_for_malware
from kivo_api.modules.sources.parsers import DocumentParseError, parse_document
from kivo_api.modules.sources.validators import (
    UploadValidationError,
    compute_sha256,
    validate_file_content,
    validate_upload_intent,
)

router = APIRouter(tags=["knowledge-vault"])


class UploadUrlRequest(BaseModel):
    workspace_id: UUID
    title: str = Field(min_length=1, max_length=255)
    file_name: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=128)
    size_bytes: int = Field(gt=0)
    rights_confirmation: bool


class UploadCompleteRequest(BaseModel):
    checksum_sha256: str = Field(min_length=64, max_length=64)
    idempotency_key: str = Field(min_length=1, max_length=128)


class VaultSearchRequest(BaseModel):
    workspace_id: UUID
    query: str = Field(min_length=1, max_length=1000)
    source_ids: list[UUID] | None = None
    top_k: int = Field(default=8, ge=1, le=25)


def _serialize_source(src: Source, version: SourceVersion | None = None) -> dict[str, Any]:
    return {
        "id": str(src.id),
        "workspace_id": str(src.workspace_id),
        "title": src.title,
        "original_filename": src.original_filename,
        "source_type": src.source_type,
        "mime_type": src.mime_type,
        "size_bytes": src.size_bytes,
        "checksum_sha256": src.checksum_sha256,
        "status": src.status,
        "rights_confirmed": src.rights_confirmed,
        "page_count": version.page_count if version else None,
        "extraction_quality": version.extraction_quality if version else None,
        "warnings": version.warnings_json if version else [],
        "parser_version": version.parser_version if version else None,
        "created_at": src.created_at.isoformat(),
        "updated_at": src.updated_at.isoformat(),
    }


@router.get("/sources")
async def list_sources(
    workspace_id: UUID = Query(...),
    status_filter: str | None = Query(default=None, alias="status"),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    stmt = select(Source).where(
        Source.workspace_id == workspace_id, Source.status != "deleted"
    )
    if status_filter:
        stmt = stmt.where(Source.status == status_filter)
    stmt = stmt.order_by(Source.created_at.desc())
    sources = (await session.execute(stmt)).scalars().all()

    items: list[dict[str, Any]] = []
    for src in sources:
        ver = (
            await session.execute(
                select(SourceVersion)
                .where(SourceVersion.source_id == src.id, SourceVersion.is_current.is_(True))
                .limit(1)
            )
        ).scalar_one_or_none()
        items.append(_serialize_source(src, ver))

    return {"items": items, "next_cursor": None}


@router.post("/sources/upload-url", status_code=status.HTTP_201_CREATED)
async def create_upload_url(
    body: UploadUrlRequest,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )

    try:
        validated = validate_upload_intent(
            file_name=body.file_name,
            mime_type=body.mime_type,
            size_bytes=body.size_bytes,
            rights_confirmation=body.rights_confirmation,
        )
    except UploadValidationError as exc:
        raise KivoError(exc.code, exc.message, status.HTTP_400_BAD_REQUEST) from exc

    # Enforce ADR-0006 workspace file count limit
    active_count = (
        await session.execute(
            select(func.count(Source.id)).where(
                Source.workspace_id == body.workspace_id, Source.status != "deleted"
            )
        )
    ).scalar_one()
    if active_count >= settings.max_files_per_workspace:
        raise KivoError(
            "WORKSPACE_FILE_LIMIT",
            f"Workspace has reached the Release 1 limit of {settings.max_files_per_workspace} files.",
            status.HTTP_409_CONFLICT,
        )

    src = Source(
        workspace_id=body.workspace_id,
        created_by=user.user_id,
        title=body.title.strip(),
        original_filename=validated.safe_filename,
        source_type=validated.source_type,
        mime_type=validated.mime_type,
        size_bytes=body.size_bytes,
        status="pending_upload",
        rights_confirmed=True,
    )
    session.add(src)
    await session.flush()

    object_key = build_opaque_source_key(
        workspace_id=body.workspace_id,
        source_id=src.id,
        version_number=1,
        ext=validated.extension,
    )
    ver = SourceVersion(
        workspace_id=body.workspace_id,
        source_id=src.id,
        version_number=1,
        object_key=object_key,
        size_bytes=body.size_bytes,
        extraction_status="pending",
        is_current=True,
    )
    session.add(ver)
    await session.flush()

    storage = get_storage()
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.signed_upload_ttl_seconds)
    upload_url = storage.generate_upload_url(
        object_key=object_key,
        content_type=validated.mime_type,
        expires_in=settings.signed_upload_ttl_seconds,
    )

    await record_audit_event(
        session,
        workspace_id=body.workspace_id,
        actor_user_id=user.user_id,
        action="source.upload_initiated",
        resource_type="source",
        resource_id=src.id,
        metadata={"source_type": validated.source_type, "size_bytes": body.size_bytes},
    )
    await session.commit()

    return {
        "source_id": str(src.id),
        "version_id": str(ver.id),
        "upload_url": upload_url,
        "required_headers": {"Content-Type": validated.mime_type},
        "expires_at": expires_at.isoformat(),
    }


@router.post("/sources/{source_id}/complete", status_code=status.HTTP_202_ACCEPTED)
async def complete_upload(
    source_id: UUID,
    body: UploadCompleteRequest,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    src = (await session.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if src is None:
        raise KivoError("NOT_FOUND", "Source not found.", status.HTTP_404_NOT_FOUND)

    await require_workspace_permission(
        session, workspace_id=src.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )

    # Idempotency check (AT-05)
    existing_job = (
        await session.execute(
            select(IngestionJob).where(
                IngestionJob.workspace_id == src.workspace_id,
                IngestionJob.idempotency_key == body.idempotency_key,
            )
        )
    ).scalar_one_or_none()
    if existing_job is not None:
        return {"job_id": str(existing_job.id), "status": existing_job.status, "idempotent": True}

    ver = (
        await session.execute(
            select(SourceVersion).where(
                SourceVersion.source_id == src.id, SourceVersion.is_current.is_(True)
            )
        )
    ).scalar_one()

    storage = get_storage()
    meta = storage.head_object(object_key=ver.object_key)
    if meta is None:
        raise KivoError(
            "UPLOAD_NOT_FOUND",
            "Uploaded object was not found in private storage.",
            status.HTTP_400_BAD_REQUEST,
        )

    data = storage.get_object_bytes(object_key=ver.object_key)
    actual_sha = compute_sha256(data)
    if actual_sha.lower() != body.checksum_sha256.lower():
        storage.delete_object(object_key=ver.object_key)
        src.status = "quarantined"
        ver.extraction_status = "quarantined"
        await session.commit()
        raise KivoError(
            "CHECKSUM_MISMATCH",
            "File integrity check failed and the upload was quarantined.",
            status.HTTP_400_BAD_REQUEST,
        )

    try:
        validate_file_content(data=data, source_type=src.source_type)
    except UploadValidationError as exc:
        storage.delete_object(object_key=ver.object_key)
        src.status = "quarantined"
        ver.extraction_status = "quarantined"
        ver.warnings_json = [{"code": exc.code, "message": exc.message}]
        await session.commit()
        raise KivoError(exc.code, exc.message, status.HTTP_400_BAD_REQUEST) from exc

    src.checksum_sha256 = actual_sha
    ver.checksum_sha256 = actual_sha
    src.status = "queued"

    job = IngestionJob(
        workspace_id=src.workspace_id,
        source_id=src.id,
        source_version_id=ver.id,
        requested_by=user.user_id,
        idempotency_key=body.idempotency_key,
        status="QUEUED",
        stage="queued",
    )
    session.add(job)
    await session.flush()

    await record_audit_event(
        session,
        workspace_id=src.workspace_id,
        actor_user_id=user.user_id,
        action="source.upload_completed",
        resource_type="source",
        resource_id=src.id,
        metadata={"job_id": str(job.id), "checksum_sha256": actual_sha[:12]},
    )
    await session.commit()
    return {"job_id": str(job.id), "status": job.status, "idempotent": False}


@router.post("/sources/direct-upload", status_code=status.HTTP_201_CREATED)
async def direct_upload_and_parse(
    workspace_id: UUID = Form(...),
    title: str = Form(...),
    rights_confirmation: bool = Form(...),
    file: UploadFile = File(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Convenience multipart upload for local development & small files.

    Runs the exact same strict validation, magic-byte check, checksum, private
    storage persistence, and coordinate-preserving parser pipeline.
    """
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )

    raw_bytes = await file.read()
    try:
        validated = validate_upload_intent(
            file_name=file.filename or "",
            mime_type=file.content_type or "application/octet-stream",
            size_bytes=len(raw_bytes),
            rights_confirmation=rights_confirmation,
        )
        validate_file_content(data=raw_bytes, source_type=validated.source_type)
    except UploadValidationError as exc:
        raise KivoError(exc.code, exc.message, status.HTTP_400_BAD_REQUEST) from exc

    scan = await scan_bytes_for_malware(raw_bytes)
    if scan.status == "INFECTED":
        await record_audit_event(
            session,
            workspace_id=workspace_id,
            actor_user_id=user.user_id,
            action="source.malware_blocked",
            resource_type="source",
            outcome="blocked",
            metadata={"signature": scan.signature or "unknown"},
        )
        await session.commit()
        raise KivoError(
            "MALWARE_DETECTED",
            "Upload blocked because a malware signature was detected.",
            status.HTTP_400_BAD_REQUEST,
        )
    if scan.status == "UNAVAILABLE" and settings.clamav_fail_closed:
        raise KivoError(
            "MALWARE_SCAN_UNAVAILABLE",
            "Upload temporarily unavailable because malware scanning is offline.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
            retryable=True,
        )

    sha = compute_sha256(raw_bytes)
    src = Source(
        workspace_id=workspace_id,
        created_by=user.user_id,
        title=title.strip()[:255],
        original_filename=validated.safe_filename,
        source_type=validated.source_type,
        mime_type=validated.mime_type,
        size_bytes=len(raw_bytes),
        checksum_sha256=sha,
        status="processing",
        rights_confirmed=True,
    )
    session.add(src)
    await session.flush()

    object_key = build_opaque_source_key(
        workspace_id=workspace_id,
        source_id=src.id,
        version_number=1,
        ext=validated.extension,
    )
    ver = SourceVersion(
        workspace_id=workspace_id,
        source_id=src.id,
        version_number=1,
        object_key=object_key,
        checksum_sha256=sha,
        size_bytes=len(raw_bytes),
        extraction_status="processing",
        is_current=True,
    )
    session.add(ver)
    await session.flush()

    # Save immutable original privately if storage is reachable
    try:
        get_storage().put_object_bytes(
            object_key=object_key, data=raw_bytes, content_type=validated.mime_type
        )
    except Exception:
        # In pure local mode without MinIO running, record honest warning in metadata
        src.metadata_json = {"storage_warning": "Object storage offline; original stored metadata only."}

    job = IngestionJob(
        workspace_id=workspace_id,
        source_id=src.id,
        source_version_id=ver.id,
        requested_by=user.user_id,
        idempotency_key=f"direct-{sha[:24]}-{src.id.hex[:8]}",
        status="PROCESSING",
        stage="parsing",
        started_at=datetime.now(UTC),
    )
    session.add(job)
    await session.flush()

    try:
        parsed = parse_document(data=raw_bytes, source_type=validated.source_type)
        for seg in parsed.segments:
            session.add(
                SourceSegment(
                    workspace_id=workspace_id,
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
    except DocumentParseError as exc:
        src.status = "quarantined" if exc.quarantined else "failed"
        ver.extraction_status = src.status
        ver.warnings_json = [{"code": exc.code, "message": exc.message}]
        job.status = "FAILED"
        job.stage = "failed"
        job.error_code = exc.code
        job.error_message = exc.message
        job.completed_at = datetime.now(UTC)

    await record_audit_event(
        session,
        workspace_id=workspace_id,
        actor_user_id=user.user_id,
        action="source.ingested",
        resource_type="source",
        resource_id=src.id,
        metadata={"status": src.status, "pages": ver.page_count},
    )
    await session.commit()
    return {"source": _serialize_source(src, ver), "job_id": str(job.id), "job_status": job.status}


@router.get("/sources/{source_id}")
async def get_source(
    source_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    src = (await session.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if src is None or src.status == "deleted":
        raise KivoError("NOT_FOUND", "Source not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=src.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    ver = (
        await session.execute(
            select(SourceVersion).where(
                SourceVersion.source_id == src.id, SourceVersion.is_current.is_(True)
            )
        )
    ).scalar_one_or_none()
    return _serialize_source(src, ver)


@router.get("/sources/{source_id}/segments")
async def list_source_segments(
    source_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    src = (await session.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if src is None or src.status == "deleted":
        raise KivoError("NOT_FOUND", "Source not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=src.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    segs = (
        await session.execute(
            select(SourceSegment)
            .where(
                SourceSegment.source_id == source_id,
                SourceSegment.workspace_id == src.workspace_id,
            )
            .order_by(SourceSegment.ordinal.asc())
        )
    ).scalars().all()
    return {
        "source_id": str(source_id),
        "items": [
            {
                "id": str(s.id),
                "ordinal": s.ordinal,
                "segment_type": s.segment_type,
                "content": s.content,
                "page_number": s.page_number,
                "slide_number": s.slide_number,
                "section_path": s.section_path,
                "table_index": s.table_index,
                "extraction_quality": s.extraction_quality,
            }
            for s in segs
        ],
    }


@router.get("/sources/{source_id}/download-url")
async def get_source_download_url(
    source_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    src = (await session.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if src is None or src.status == "deleted":
        raise KivoError("NOT_FOUND", "Source not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=src.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    ver = (
        await session.execute(
            select(SourceVersion).where(
                SourceVersion.source_id == src.id, SourceVersion.is_current.is_(True)
            )
        )
    ).scalar_one()
    url = get_storage().generate_download_url(
        object_key=ver.object_key,
        filename=src.original_filename,
        expires_in=settings.signed_download_ttl_seconds,
    )
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.signed_download_ttl_seconds)
    return {"download_url": url, "expires_at": expires_at.isoformat()}


@router.delete("/sources/{source_id}", status_code=status.HTTP_202_ACCEPTED)
async def delete_source(
    source_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    src = (await session.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if src is None:
        raise KivoError("NOT_FOUND", "Source not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session,
        workspace_id=src.workspace_id,
        user_id=user.user_id,
        permission=Permission.DELETE_SOURCE,
    )
    versions = (
        await session.execute(select(SourceVersion).where(SourceVersion.source_id == src.id))
    ).scalars().all()
    storage_deleted = 0
    for ver in versions:
        try:
            get_storage().delete_object(object_key=ver.object_key)
            storage_deleted += 1
        except Exception:
            pass

    now = datetime.now(UTC)
    del_req = DeletionRequest(
        workspace_id=src.workspace_id,
        requested_by=user.user_id,
        target_type="source",
        target_id=str(src.id),
        status="completed",
        completed_at=now,
        lineage_report_json={
            "versions_removed": len(versions),
            "storage_objects_deleted": storage_deleted,
            "tombstone_days": settings.deletion_tombstone_retention_days,
        },
    )
    session.add(del_req)
    session.add(
        DeletionTombstone(
            target_type="source",
            target_id=str(src.id),
            deleted_at=now,
            expires_at=now + timedelta(days=settings.deletion_tombstone_retention_days),
        )
    )
    await record_audit_event(
        session,
        workspace_id=src.workspace_id,
        actor_user_id=user.user_id,
        action="source.deleted",
        resource_type="source",
        resource_id=src.id,
        metadata={"versions_removed": len(versions)},
    )
    await session.delete(src)
    await session.commit()
    return {"status": "deleted", "deletion_request_id": str(del_req.id)}


@router.get("/jobs/{job_id}")
async def get_job(
    job_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    job = (
        await session.execute(select(IngestionJob).where(IngestionJob.id == job_id))
    ).scalar_one_or_none()
    if job is None:
        raise KivoError("NOT_FOUND", "Job not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=job.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    return {
        "id": str(job.id),
        "workspace_id": str(job.workspace_id),
        "source_id": str(job.source_id),
        "status": job.status,
        "stage": job.stage,
        "attempts": job.attempts,
        "warnings": job.warnings_json,
        "error_code": job.error_code,
        "error_message": job.error_message,
        "created_at": job.created_at.isoformat(),
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


@router.post("/vault/search")
async def search_vault(
    body: VaultSearchRequest,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    hits = await retrieve_authorized_segments(
        session,
        workspace_id=body.workspace_id,
        query=body.query,
        source_ids=body.source_ids,
        top_k=body.top_k,
    )
    return {
        "items": [
            {
                "tag": h.tag,
                "segment_id": str(h.segment_id),
                "source_id": str(h.source_id),
                "source_title": h.source_title,
                "segment_type": h.segment_type,
                "content": h.content,
                "location_label": h.location_label,
                "page_number": h.page_number,
                "slide_number": h.slide_number,
                "section_path": h.section_path,
                "score": h.score,
            }
            for h in hits
        ]
    }
