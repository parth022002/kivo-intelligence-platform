from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.config import settings
from kivo_api.core.database import get_db
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.identity import ConsentRecord, User, UserPreference, WorkspaceMember
from kivo_api.models.platform import DeletionRequest, DeletionTombstone
from kivo_api.modules.audit.service import record_audit_event

router = APIRouter(tags=["users-privacy"])


class PreferencesUpdate(BaseModel):
    theme: str | None = Field(default=None, pattern="^(dark|light|system)$")
    preferred_language: str | None = Field(default=None, max_length=32)
    timezone: str | None = Field(default=None, max_length=64)
    default_tutor_mode: str | None = Field(
        default=None, pattern="^(TUTOR|GUIDED|WORKED_EXAMPLE|DIRECT)$"
    )
    default_depth: str | None = Field(default=None, pattern="^(CONCISE|STANDARD|DEEP)$")
    review_notifications: bool | None = None
    reduced_motion: bool | None = None
    is_adult_confirmed: bool | None = None


class ConsentIn(BaseModel):
    purpose_id: str = Field(min_length=1, max_length=100)
    notice_version: str = Field(min_length=1, max_length=64)
    granted: bool


class AccountDeletionIn(BaseModel):
    confirm_phrase: str = Field(min_length=1)


@router.get("/users/me")
async def get_me(
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
    prefs = (
        await session.execute(select(UserPreference).where(UserPreference.user_id == user.user_id))
    ).scalar_one_or_none()
    if prefs is None:
        prefs = UserPreference(user_id=user.user_id)
        session.add(prefs)
        await session.commit()
        await session.refresh(prefs)

    return {
        "id": str(db_user.id),
        "email": db_user.email,
        "display_name": db_user.display_name,
        "is_adult_confirmed": db_user.is_adult_confirmed,
        "preferences": {
            "theme": prefs.theme,
            "preferred_language": prefs.preferred_language,
            "timezone": prefs.timezone,
            "default_tutor_mode": prefs.default_tutor_mode,
            "default_depth": prefs.default_depth,
            "review_notifications": prefs.review_notifications,
            "reduced_motion": prefs.reduced_motion,
        },
    }


@router.patch("/users/me/preferences")
async def update_preferences(
    body: PreferencesUpdate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    prefs = (
        await session.execute(select(UserPreference).where(UserPreference.user_id == user.user_id))
    ).scalar_one_or_none()
    if prefs is None:
        prefs = UserPreference(user_id=user.user_id)
        session.add(prefs)

    for field_name in (
        "theme",
        "preferred_language",
        "timezone",
        "default_tutor_mode",
        "default_depth",
        "review_notifications",
        "reduced_motion",
    ):
        val = getattr(body, field_name)
        if val is not None:
            setattr(prefs, field_name, val)

    if body.is_adult_confirmed is not None:
        db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
        db_user.is_adult_confirmed = body.is_adult_confirmed

    await record_audit_event(
        session,
        actor_user_id=user.user_id,
        action="user.preferences_updated",
        resource_type="user_preferences",
        resource_id=user.user_id,
    )
    await session.commit()
    return {
        "theme": prefs.theme,
        "preferred_language": prefs.preferred_language,
        "timezone": prefs.timezone,
        "default_tutor_mode": prefs.default_tutor_mode,
        "default_depth": prefs.default_depth,
        "review_notifications": prefs.review_notifications,
        "reduced_motion": prefs.reduced_motion,
    }


@router.post("/users/me/consent", status_code=status.HTTP_201_CREATED)
async def record_consent(
    body: ConsentIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rec = (
        await session.execute(
            select(ConsentRecord).where(
                ConsentRecord.user_id == user.user_id,
                ConsentRecord.purpose_id == body.purpose_id,
                ConsentRecord.notice_version == body.notice_version,
            )
        )
    ).scalar_one_or_none()
    if rec is None:
        rec = ConsentRecord(
            user_id=user.user_id,
            purpose_id=body.purpose_id,
            notice_version=body.notice_version,
            granted=body.granted,
        )
        session.add(rec)
    else:
        rec.granted = body.granted
        rec.recorded_at = datetime.now(UTC)
    await session.commit()
    return {"id": str(rec.id), "purpose_id": rec.purpose_id, "granted": rec.granted}


@router.get("/privacy/export")
async def export_user_data(
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Authenticated user-scoped personal data export (KSS-065)."""
    db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
    memberships = (
        await session.execute(
            select(WorkspaceMember).where(WorkspaceMember.user_id == user.user_id)
        )
    ).scalars().all()
    consents = (
        await session.execute(select(ConsentRecord).where(ConsentRecord.user_id == user.user_id))
    ).scalars().all()

    await record_audit_event(
        session,
        actor_user_id=user.user_id,
        action="privacy.data_exported",
        resource_type="user",
        resource_id=user.user_id,
    )
    await session.commit()
    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "user": {
            "id": str(db_user.id),
            "email": db_user.email,
            "display_name": db_user.display_name,
            "created_at": db_user.created_at.isoformat(),
        },
        "workspaces": [
            {"workspace_id": str(m.workspace_id), "role": m.role, "status": m.status}
            for m in memberships
        ],
        "consents": [
            {
                "purpose_id": c.purpose_id,
                "notice_version": c.notice_version,
                "granted": c.granted,
                "recorded_at": c.recorded_at.isoformat(),
            }
            for c in consents
        ],
        "backup_note": (
            f"Deleted records remain in encrypted rolling backups until expiry "
            f"({settings.deletion_tombstone_retention_days} days tombstone replay)."
        ),
    }


@router.post("/privacy/deletion-requests", status_code=status.HTTP_202_ACCEPTED)
async def request_account_deletion(
    body: AccountDeletionIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if body.confirm_phrase.strip().upper() != "DELETE":
        return {"status": "rejected", "message": "Please type DELETE to confirm account closure."}
    now = datetime.now(UTC)
    req = DeletionRequest(
        requested_by=user.user_id,
        target_type="account",
        target_id=str(user.user_id),
        status="requested",
        lineage_report_json={
            "note": "Account deletion queued. Backup tombstones retained for 30 days.",
        },
    )
    tombstone = DeletionTombstone(
        target_type="account",
        target_id=str(user.user_id),
        deleted_at=now,
        expires_at=now + timedelta(days=settings.deletion_tombstone_retention_days),
    )
    session.add(req)
    session.add(tombstone)
    await record_audit_event(
        session,
        actor_user_id=user.user_id,
        action="privacy.account_deletion_requested",
        resource_type="user",
        resource_id=user.user_id,
    )
    await session.commit()
    return {"request_id": str(req.id), "status": req.status, "target_type": req.target_type}


@router.get("/privacy/deletion-requests")
async def list_deletion_requests(
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await session.execute(
            select(DeletionRequest)
            .where(DeletionRequest.requested_by == user.user_id)
            .order_by(DeletionRequest.created_at.desc())
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "target_type": r.target_type,
                "target_id": r.target_id,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
                "lineage_report": r.lineage_report_json,
            }
            for r in rows
        ]
    }
