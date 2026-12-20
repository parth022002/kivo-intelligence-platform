"""Authoritative RBAC permission matrix and workspace access enforcement (KSS-008, KSS-015)."""

from enum import StrEnum
from uuid import UUID

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.errors import KivoError
from kivo_api.models.identity import WorkspaceMember


class WorkspaceRole(StrEnum):
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


class Permission(StrEnum):
    READ = "read"
    WRITE = "write"
    DELETE_SOURCE = "delete_source"
    DELETE_WORKSPACE = "delete_workspace"
    EXPORT = "export"
    MANAGE_MEMBERS = "manage_members"
    MANAGE_WORKSPACE = "manage_workspace"
    RUN_AI = "run_ai"
    APPROVE_ACTION = "approve_action"


ROLE_PERMISSIONS: dict[WorkspaceRole, frozenset[Permission]] = {
    WorkspaceRole.OWNER: frozenset(Permission),
    WorkspaceRole.EDITOR: frozenset(
        {
            Permission.READ,
            Permission.WRITE,
            Permission.EXPORT,
            Permission.RUN_AI,
            Permission.APPROVE_ACTION,
        }
    ),
    WorkspaceRole.VIEWER: frozenset({Permission.READ}),
}


def role_has_permission(role: str, permission: Permission) -> bool:
    try:
        ws_role = WorkspaceRole(role)
    except ValueError:
        return False
    return permission in ROLE_PERMISSIONS[ws_role]


async def require_workspace_permission(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    user_id: UUID,
    permission: Permission,
) -> WorkspaceMember:
    """Resolve membership from PostgreSQL and enforce explicit permission.

    Denies by default (404 to prevent cross-tenant existence enumeration on READ,
    403 when member exists but lacks required role permission).
    """
    stmt = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id,
        WorkspaceMember.status == "active",
    )
    member = (await session.execute(stmt)).scalar_one_or_none()
    if member is None:
        raise KivoError(
            code="NOT_FOUND",
            message="Workspace not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if not role_has_permission(member.role, permission):
        raise KivoError(
            code="FORBIDDEN",
            message="You do not have permission to perform this action in this workspace.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return member
