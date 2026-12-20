"""Redacted append-only audit event recording (KSS-024, KIV-PLT-007)."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.logging import correlation_id_var, redact_value
from kivo_api.models.platform import AuditEvent


async def record_audit_event(
    session: AsyncSession,
    *,
    action: str,
    resource_type: str,
    resource_id: str | UUID | None = None,
    workspace_id: UUID | None = None,
    actor_user_id: UUID | None = None,
    outcome: str = "success",
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    safe_meta = redact_value(metadata or {})
    event = AuditEvent(
        workspace_id=workspace_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        outcome=outcome,
        correlation_id=correlation_id_var.get() or None,
        metadata_json=safe_meta,
    )
    session.add(event)
    await session.flush()
    return event
