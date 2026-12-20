import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.config import settings
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.identity import Workspace, WorkspaceMember
from kivo_api.models.platform import AuditEvent, DeletionRequest, DeletionTombstone
from kivo_api.modules.audit.service import record_audit_event

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48] or "workspace"
    return f"{cleaned}-{uuid4().hex[:8]}"


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    workspace_type: str = Field(default="personal", pattern="^(personal|team)$")


class WorkspaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    status: str | None = Field(default=None, pattern="^(active|archived)$")


def _serialize_workspace(ws: Workspace, role: str) -> dict[str, Any]:
    return {
        "id": str(ws.id),
        "name": ws.name,
        "slug": ws.slug,
        "description": ws.description,
        "workspace_type": ws.workspace_type,
        "visibility": ws.visibility,
        "status": ws.status,
        "role": role,
        "created_at": ws.created_at.isoformat(),
        "updated_at": ws.updated_at.isoformat(),
    }


@router.get("")
async def list_workspaces(
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = (
        select(Workspace, WorkspaceMember.role)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(
            WorkspaceMember.user_id == user.user_id,
            WorkspaceMember.status == "active",
            Workspace.status != "deleting",
        )
        .order_by(Workspace.updated_at.desc())
    )
    rows = (await session.execute(stmt)).all()
    return {
        "items": [_serialize_workspace(ws, role) for ws, role in rows],
        "next_cursor": None,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_workspace(
    body: WorkspaceCreate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    ws = Workspace(
        name=body.name.strip(),
        slug=_slugify(body.name),
        description=body.description.strip() if body.description else None,
        workspace_type=body.workspace_type,
        visibility="private",
        created_by=user.user_id,
    )
    session.add(ws)
    await session.flush()

    member = WorkspaceMember(
        workspace_id=ws.id,
        user_id=user.user_id,
        role="owner",
        status="active",
    )
    session.add(member)
    await record_audit_event(
        session,
        workspace_id=ws.id,
        actor_user_id=user.user_id,
        action="workspace.created",
        resource_type="workspace",
        resource_id=ws.id,
        metadata={"workspace_type": ws.workspace_type},
    )
    await session.commit()
    return _serialize_workspace(ws, "owner")


@router.get("/{workspace_id}")
async def get_workspace(
    workspace_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    member = await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    ws = (await session.execute(select(Workspace).where(Workspace.id == workspace_id))).scalar_one()
    return _serialize_workspace(ws, member.role)


@router.patch("/{workspace_id}")
async def update_workspace(
    workspace_id: UUID,
    body: WorkspaceUpdate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    member = await require_workspace_permission(
        session,
        workspace_id=workspace_id,
        user_id=user.user_id,
        permission=Permission.MANAGE_WORKSPACE,
    )
    ws = (await session.execute(select(Workspace).where(Workspace.id == workspace_id))).scalar_one()
    if body.name is not None:
        ws.name = body.name.strip()
    if body.description is not None:
        ws.description = body.description.strip()
    if body.status is not None:
        ws.status = body.status

    await record_audit_event(
        session,
        workspace_id=workspace_id,
        actor_user_id=user.user_id,
        action="workspace.updated",
        resource_type="workspace",
        resource_id=workspace_id,
        metadata={"status": ws.status},
    )
    await session.commit()
    return _serialize_workspace(ws, member.role)


@router.delete("/{workspace_id}", status_code=status.HTTP_202_ACCEPTED)
async def delete_workspace(
    workspace_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session,
        workspace_id=workspace_id,
        user_id=user.user_id,
        permission=Permission.DELETE_WORKSPACE,
    )
    ws = (
        await session.execute(select(Workspace).where(Workspace.id == workspace_id))
    ).scalar_one_or_none()
    if ws is None:
        raise KivoError("NOT_FOUND", "Workspace not found.", status.HTTP_404_NOT_FOUND)

    now = datetime.now(UTC)
    del_req = DeletionRequest(
        workspace_id=workspace_id,
        requested_by=user.user_id,
        target_type="workspace",
        target_id=str(workspace_id),
        status="completed",
        completed_at=now,
        lineage_report_json={"workspace_deleted": True, "tombstone_days": settings.deletion_tombstone_retention_days},
    )
    session.add(del_req)
    session.add(
        DeletionTombstone(
            target_type="workspace",
            target_id=str(workspace_id),
            deleted_at=now,
            expires_at=now + timedelta(days=settings.deletion_tombstone_retention_days),
        )
    )
    await record_audit_event(
        session,
        workspace_id=None,
        actor_user_id=user.user_id,
        action="workspace.deleted",
        resource_type="workspace",
        resource_id=workspace_id,
    )
    await session.delete(ws)
    await session.commit()
    return {"status": "deleted", "deletion_request_id": str(del_req.id)}


@router.get("/{workspace_id}/audit-events")
async def list_audit_events(
    workspace_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(AuditEvent)
            .where(AuditEvent.workspace_id == workspace_id)
            .order_by(AuditEvent.occurred_at.desc())
            .limit(100)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(ev.id),
                "action": ev.action,
                "resource_type": ev.resource_type,
                "resource_id": ev.resource_id,
                "outcome": ev.outcome,
                "correlation_id": ev.correlation_id,
                "metadata": ev.metadata_json,
                "occurred_at": ev.occurred_at.isoformat(),
            }
            for ev in rows
        ]
    }
