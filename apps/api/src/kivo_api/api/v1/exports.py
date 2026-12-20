"""Export endpoints (PDF/DOCX) with provenance & AI-assistance label (KIV-ART-002)."""

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.config import settings
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.learning import Subject, Topic
from kivo_api.models.platform import Artifact, ExportJob
from kivo_api.models.sources import Source
from kivo_api.modules.audit.service import record_audit_event
from kivo_api.modules.exports.renderer import render_markdown_to_docx, render_markdown_to_pdf

router = APIRouter(prefix="/exports", tags=["exports"])


class ExportCreateIn(BaseModel):
    workspace_id: UUID
    export_format: str = Field(pattern="^(pdf|docx)$")
    subject_id: UUID | None = None
    artifact_id: UUID | None = None
    title: str | None = Field(default=None, max_length=200)


@router.get("")
async def list_exports(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(ExportJob)
            .where(ExportJob.workspace_id == workspace_id)
            .order_by(ExportJob.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(e.id),
                "export_format": e.export_format,
                "status": e.status,
                "checksum_sha256": e.checksum_sha256,
                "expires_at": e.expires_at.isoformat() if e.expires_at else None,
                "created_at": e.created_at.isoformat(),
            }
            for e in rows
        ]
    }


@router.post("/download", status_code=status.HTTP_200_OK)
async def generate_and_download_export(
    body: ExportCreateIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> Response:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.EXPORT
    )

    title = body.title or "KIVO Study Pack"
    markdown_lines: list[str] = []
    references: list[str] = []
    is_ai_assisted = False

    if body.artifact_id is not None:
        art = (
            await session.execute(
                select(Artifact).where(
                    Artifact.id == body.artifact_id, Artifact.workspace_id == body.workspace_id
                )
            )
        ).scalar_one_or_none()
        if art is None:
            raise KivoError("NOT_FOUND", "Artifact not found.", status.HTTP_404_NOT_FOUND)
        title = art.title
        markdown_lines.append(art.content_markdown)
        is_ai_assisted = art.is_ai_assisted
    elif body.subject_id is not None:
        subj = (
            await session.execute(
                select(Subject).where(
                    Subject.id == body.subject_id, Subject.workspace_id == body.workspace_id
                )
            )
        ).scalar_one_or_none()
        if subj is None:
            raise KivoError("NOT_FOUND", "Subject not found.", status.HTTP_404_NOT_FOUND)
        title = f"{subj.title} — Study Pack"
        markdown_lines.append(f"## Goal\n{subj.goal.replace('_', ' ').title()}")
        if subj.target_outcome:
            markdown_lines.append(subj.target_outcome)
        topics = (
            await session.execute(
                select(Topic).where(Topic.subject_id == subj.id).order_by(Topic.sort_order.asc())
            )
        ).scalars().all()
        if topics:
            markdown_lines.append("## Topic Map")
            for t in topics:
                prov = " (Inferred)" if t.is_inferred else ""
                markdown_lines.append(f"- {t.label}{prov}")
                if t.description:
                    markdown_lines.append(f"  {t.description}")
        sources = (
            await session.execute(
                select(Source).where(
                    Source.workspace_id == body.workspace_id,
                    Source.status.in_(["ready", "partial"]),
                )
            )
        ).scalars().all()
        references = [f"{s.title} ({s.original_filename})" for s in sources]
        is_ai_assisted = any(t.is_inferred for t in topics)
    else:
        markdown_lines.append("Workspace summary exported from KIVO Intelligence Platform.")

    body_text = "\n\n".join(markdown_lines)
    if body.export_format == "pdf":
        file_bytes = render_markdown_to_pdf(
            title=title,
            markdown_body=body_text,
            references=references,
            is_ai_assisted=is_ai_assisted,
        )
        media_type = "application/pdf"
        ext = "pdf"
    else:
        file_bytes = render_markdown_to_docx(
            title=title,
            markdown_body=body_text,
            references=references,
            is_ai_assisted=is_ai_assisted,
        )
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ext = "docx"

    sha = hashlib.sha256(file_bytes).hexdigest()
    now = datetime.now(UTC)
    job = ExportJob(
        workspace_id=body.workspace_id,
        requested_by=user.user_id,
        artifact_id=body.artifact_id,
        subject_id=body.subject_id,
        export_format=ext,
        status="READY",
        checksum_sha256=sha,
        expires_at=now + timedelta(seconds=settings.export_link_ttl_seconds),
    )
    session.add(job)
    await record_audit_event(
        session,
        workspace_id=body.workspace_id,
        actor_user_id=user.user_id,
        action="export.generated",
        resource_type="export_job",
        resource_id=job.id,
        metadata={"format": ext, "checksum": sha[:12]},
    )
    await session.commit()

    safe_filename = "".join(c for c in title if c.isalnum() or c in " -_").strip()[:60] or "kivo-export"
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}.{ext}"',
            "X-Export-SHA256": sha,
            "Cache-Control": "no-store",
        },
    )
