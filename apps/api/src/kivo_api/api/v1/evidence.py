"""Evidence Intelligence endpoints (KIV-EVD-001, KIV-EVD-002, KIV-EVD-003)."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.evidence import Claim, ClaimEvidence
from kivo_api.models.sources import Source, SourceSegment

router = APIRouter(prefix="/evidence", tags=["evidence"])


class ClaimCreate(BaseModel):
    workspace_id: UUID
    text: str = Field(min_length=1, max_length=2000)
    claim_type: str = Field(
        default="DIRECT_FACT",
        pattern="^(DIRECT_FACT|INFERENCE|ASSUMPTION|RECOMMENDATION)$",
    )
    segment_id: UUID | None = None
    relation: str = Field(default="SUPPORTS", pattern="^(SUPPORTS|QUALIFIES|CONTRADICTS)$")


@router.get("/segments/{segment_id}")
async def resolve_segment_preview(
    segment_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Permission-checked server-issued citation resolution (KIV-EVD-002)."""
    seg = (
        await session.execute(select(SourceSegment).where(SourceSegment.id == segment_id))
    ).scalar_one_or_none()
    if seg is None:
        raise KivoError("NOT_FOUND", "Evidence segment not found.", status.HTTP_404_NOT_FOUND)

    await require_workspace_permission(
        session, workspace_id=seg.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    src = (
        await session.execute(select(Source).where(Source.id == seg.source_id))
    ).scalar_one_or_none()
    if src is None or src.status == "deleted":
        raise KivoError(
            "SOURCE_UNAVAILABLE", "The underlying source has been removed.", status.HTTP_404_NOT_FOUND
        )

    return {
        "segment_id": str(seg.id),
        "source_id": str(src.id),
        "source_title": src.title,
        "source_type": src.source_type,
        "segment_type": seg.segment_type,
        "content": seg.content,
        "page_number": seg.page_number,
        "slide_number": seg.slide_number,
        "section_path": seg.section_path,
        "table_index": seg.table_index,
        "extraction_quality": seg.extraction_quality,
    }


@router.post("/claims", status_code=status.HTTP_201_CREATED)
async def create_claim(
    body: ClaimCreate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )

    ev_status = "UNVERIFIED"
    if body.segment_id is not None:
        seg = (
            await session.execute(
                select(SourceSegment).where(
                    SourceSegment.id == body.segment_id,
                    SourceSegment.workspace_id == body.workspace_id,
                )
            )
        ).scalar_one_or_none()
        if seg is None:
            raise KivoError(
                "INVALID_SEGMENT_REF",
                "Referenced segment does not exist in this workspace.",
                status.HTTP_400_BAD_REQUEST,
            )
        ev_status = "DIRECTLY_SUPPORTED" if body.relation == "SUPPORTS" else "CONFLICTING"

    claim = Claim(
        workspace_id=body.workspace_id,
        text=body.text.strip(),
        claim_type=body.claim_type,
        evidence_status=ev_status,
        created_by_kind="USER",
        created_by_user_id=user.user_id,
    )
    session.add(claim)
    await session.flush()

    if body.segment_id is not None:
        session.add(
            ClaimEvidence(
                workspace_id=body.workspace_id,
                claim_id=claim.id,
                segment_id=body.segment_id,
                relation=body.relation,
                verification_status="PENDING",
            )
        )
    await session.commit()
    return {
        "id": str(claim.id),
        "text": claim.text,
        "claim_type": claim.claim_type,
        "evidence_status": claim.evidence_status,
    }


@router.get("/claims/{claim_id}")
async def get_claim(
    claim_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    claim = (await session.execute(select(Claim).where(Claim.id == claim_id))).scalar_one_or_none()
    if claim is None:
        raise KivoError("NOT_FOUND", "Claim not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=claim.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    links = (
        await session.execute(select(ClaimEvidence).where(ClaimEvidence.claim_id == claim.id))
    ).scalars().all()
    return {
        "id": str(claim.id),
        "workspace_id": str(claim.workspace_id),
        "text": claim.text,
        "claim_type": claim.claim_type,
        "evidence_status": claim.evidence_status,
        "evidence": [
            {
                "id": str(link.id),
                "segment_id": str(link.segment_id),
                "relation": link.relation,
                "verification_status": link.verification_status,
                "excerpt": link.excerpt,
            }
            for link in links
        ],
    }
