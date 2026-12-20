"""Fix infinite recursion in workspace_members RLS policy using non-recursive helper.

Replaces self-referencing subqueries on `workspace_members` with narrow
`SECURITY DEFINER` helper functions pinned to `search_path = public, pg_temp`
that strictly evaluate membership for `kivo_current_user_id()`.

Revision ID: 0004_fix_wm_rls_recursion
Revises: 0003_platform_status_events
Create Date: 2026-12-20
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004_fix_wm_rls_recursion"
down_revision: str | None = "0003_platform_status_events"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.execute(
        """
        CREATE OR REPLACE FUNCTION kivo_is_workspace_member(target_ws uuid) RETURNS boolean
        LANGUAGE sql STABLE SECURITY DEFINER
        SET search_path = public, pg_temp AS $$
          SELECT EXISTS (
            SELECT 1 FROM workspace_members wm
            WHERE wm.workspace_id = target_ws
              AND wm.user_id = kivo_current_user_id()
              AND wm.status = 'active'
          );
        $$;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION kivo_is_workspace_owner(target_ws uuid) RETURNS boolean
        LANGUAGE sql STABLE SECURITY DEFINER
        SET search_path = public, pg_temp AS $$
          SELECT EXISTS (
            SELECT 1 FROM workspace_members wm
            WHERE wm.workspace_id = target_ws
              AND wm.user_id = kivo_current_user_id()
              AND wm.role = 'owner'
              AND wm.status = 'active'
          );
        $$;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION kivo_is_workspace_creator(target_ws uuid) RETURNS boolean
        LANGUAGE sql STABLE SECURITY DEFINER
        SET search_path = public, pg_temp AS $$
          SELECT EXISTS (
            SELECT 1 FROM workspaces w
            WHERE w.id = target_ws
              AND w.created_by = kivo_current_user_id()
          );
        $$;
        """
    )

    # Replace recursive policies on workspace_members
    op.execute("DROP POLICY IF EXISTS wm_select ON workspace_members;")
    op.execute("DROP POLICY IF EXISTS wm_insert ON workspace_members;")
    op.execute("DROP POLICY IF EXISTS wm_modify ON workspace_members;")
    op.execute("DROP POLICY IF EXISTS wm_delete ON workspace_members;")

    op.execute(
        """
        CREATE POLICY wm_select ON workspace_members
        FOR SELECT
        USING (
          kivo_is_service('worker')
          OR user_id = kivo_current_user_id()
          OR kivo_is_workspace_member(workspace_id)
        );
        """
    )
    op.execute(
        """
        CREATE POLICY wm_insert ON workspace_members
        FOR INSERT
        WITH CHECK (
          (user_id = kivo_current_user_id() AND role = 'owner' AND kivo_is_workspace_creator(workspace_id))
          OR kivo_is_workspace_owner(workspace_id)
        );
        """
    )
    op.execute(
        """
        CREATE POLICY wm_modify ON workspace_members
        FOR UPDATE
        USING (kivo_is_workspace_owner(workspace_id));
        """
    )
    op.execute(
        """
        CREATE POLICY wm_delete ON workspace_members
        FOR DELETE
        USING (kivo_is_workspace_owner(workspace_id));
        """
    )

    # Also update workspaces policies to use the helper cleanly (breaks cross-table cycle too)
    op.execute("DROP POLICY IF EXISTS workspaces_select ON workspaces;")
    op.execute("DROP POLICY IF EXISTS workspaces_update ON workspaces;")
    op.execute("DROP POLICY IF EXISTS workspaces_delete ON workspaces;")
    op.execute(
        """
        CREATE POLICY workspaces_select ON workspaces
        FOR SELECT
        USING (
          kivo_is_service('worker')
          OR created_by = kivo_current_user_id()
          OR kivo_is_workspace_member(id)
        );
        """
    )
    op.execute(
        """
        CREATE POLICY workspaces_update ON workspaces
        FOR UPDATE
        USING (kivo_is_workspace_owner(id));
        """
    )
    op.execute(
        """
        CREATE POLICY workspaces_delete ON workspaces
        FOR DELETE
        USING (kivo_is_workspace_owner(id));
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute("DROP FUNCTION IF EXISTS kivo_is_workspace_creator(uuid);")
    op.execute("DROP FUNCTION IF EXISTS kivo_is_workspace_owner(uuid);")
    op.execute("DROP FUNCTION IF EXISTS kivo_is_workspace_member(uuid);")
