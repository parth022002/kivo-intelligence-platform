"""Public contact, suggestion & bug-report endpoint for KIVO (developer: Parth Ahuja).

Persists submissions inside the existing append-only `audit_events` table under
`action='contact.submitted'` — works immediately on Neon Postgres (`kivo_app`)
with zero schema migration required.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.database import get_db
from kivo_api.core.rate_limit import enforce_rate_limit
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.platform import AuditEvent

router = APIRouter(prefix="/contact", tags=["contact"])


class ContactMessageIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=200)
    category: str = Field(
        default="suggestion",
        pattern="^(suggestion|issue|feedback|other)$",
    )
    subject: str = Field(min_length=3, max_length=160)
    message: str = Field(min_length=10, max_length=3000)


@router.post("", status_code=status.HTTP_201_CREATED)
async def submit_contact_message(
    body: ContactMessageIn,
    request: Request,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    client_ip = request.client.host if request.client else "unknown"
    await enforce_rate_limit(key=f"contact:{client_ip}", limit=5, window_seconds=60)

    ev = AuditEvent(
        workspace_id=None,
        actor_user_id=user.user_id,
        action="contact.submitted",
        resource_type="contact_message",
        outcome="success",
        metadata_json={
            "name": body.name.strip(),
            "email": body.email.strip(),
            "category": body.category,
            "subject": body.subject.strip(),
            "message": body.message.strip(),
        },
    )
    session.add(ev)
    await session.commit()
    return {
        "id": str(ev.id),
        "status": "received",
        "message": "Thank you! Your message has been received by Parth Ahuja.",
    }


@router.get("")
async def list_contact_messages(
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await session.execute(
            select(AuditEvent)
            .where(
                AuditEvent.actor_user_id == user.user_id,
                AuditEvent.action == "contact.submitted",
            )
            .order_by(AuditEvent.occurred_at.desc())
            .limit(20)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "occurred_at": r.occurred_at.isoformat(),
                **(r.metadata_json or {}),
            }
            for r in rows
        ]
    }
