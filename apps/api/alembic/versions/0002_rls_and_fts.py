"""Enable FORCE ROW LEVEL SECURITY, tenant policies, FTS index, and app role grants.

Implements KSS-009, KSS-010, KSS-011, KSS-012, SEC-T02, and ADR-0007.
Every workspace-owned table enforces workspace membership against
transaction-scoped `current_setting('app.user_id', true)`.
Missing or malformed context denies all rows (fail closed).

Revision ID: 0002_rls_and_fts
Revises: 0001_kivo_r1_schema
Create Date: 2026-12-20
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002_rls_and_fts"
down_revision: str | None = "0001_kivo_r1_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WORKSPACE_SCOPED_TABLES = [
    "sources",
    "source_versions",
    "source_segments",
    "ingestion_jobs",
    "source_permissions",
    "claims",
    "claim_evidence",
    "subjects",
    "learning_outcomes",
    "topics",
    "topic_edges",
    "questions",
    "question_options",
    "diagnostic_sessions",
    "attempts",
    "misconceptions",
    "review_items",
    "tutor_sessions",
    "tutor_turns",
    "application_tasks",
    "ai_runs",
    "artifacts",
    "export_jobs",
    "usage_events",
    "idempotency_keys",
]

WRITE_RESTRICTED_ROLES = "('owner', 'editor')"


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    # Helper functions — SECURITY DEFINER avoided; STABLE SQL evaluating transaction settings
    op.execute(
        """
        CREATE OR REPLACE FUNCTION kivo_current_user_id() RETURNS uuid
        LANGUAGE plpgsql STABLE AS $$
        DECLARE
          raw_val text;
        BEGIN
          raw_val := NULLIF(current_setting('app.user_id', true), '');
          IF raw_val IS NULL THEN
            RETURN NULL;
          END IF;
          RETURN raw_val::uuid;
        EXCEPTION WHEN invalid_text_representation THEN
          RETURN NULL;
        END;
        $$;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION kivo_is_service(expected text) RETURNS boolean
        LANGUAGE sql STABLE AS $$
          SELECT COALESCE(current_setting('app.service_role', true), '') = expected;
        $$;
        """
    )

    # Full-text search index on source_segments.content for hybrid retrieval
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_source_segments_fts
        ON source_segments
        USING GIN (to_tsvector('english', content));
        """
    )

    # Users table: user can read/update self; identity_provisioner can insert/select during login
    op.execute("ALTER TABLE users ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE users FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY users_self_or_provision ON users
        FOR ALL
        USING (id = kivo_current_user_id() OR kivo_is_service('identity_provisioner'))
        WITH CHECK (id = kivo_current_user_id() OR kivo_is_service('identity_provisioner'));
        """
    )

    # User preferences: owner only
    op.execute("ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE user_preferences FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY user_prefs_self ON user_preferences
        FOR ALL
        USING (user_id = kivo_current_user_id())
        WITH CHECK (user_id = kivo_current_user_id());
        """
    )

    # Consent records: owner only
    op.execute("ALTER TABLE consent_records ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE consent_records FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY consent_self ON consent_records
        FOR ALL
        USING (user_id = kivo_current_user_id())
        WITH CHECK (user_id = kivo_current_user_id());
        """
    )

    # Workspaces: members can SELECT; owner can UPDATE/DELETE; authenticated users can INSERT
    op.execute("ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE workspaces FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY workspaces_select ON workspaces
        FOR SELECT
        USING (
          kivo_is_service('worker')
          OR created_by = kivo_current_user_id()
          OR EXISTS (
            SELECT 1 FROM workspace_members wm
            WHERE wm.workspace_id = workspaces.id
              AND wm.user_id = kivo_current_user_id()
              AND wm.status = 'active'
          )
        );
        """
    )
    op.execute(
        """
        CREATE POLICY workspaces_insert ON workspaces
        FOR INSERT
        WITH CHECK (created_by = kivo_current_user_id());
        """
    )
    op.execute(
        """
        CREATE POLICY workspaces_update ON workspaces
        FOR UPDATE
        USING (
          EXISTS (
            SELECT 1 FROM workspace_members wm
            WHERE wm.workspace_id = workspaces.id
              AND wm.user_id = kivo_current_user_id()
              AND wm.role = 'owner'
              AND wm.status = 'active'
          )
        );
        """
    )
    op.execute(
        """
        CREATE POLICY workspaces_delete ON workspaces
        FOR DELETE
        USING (
          EXISTS (
            SELECT 1 FROM workspace_members wm
            WHERE wm.workspace_id = workspaces.id
              AND wm.user_id = kivo_current_user_id()
              AND wm.role = 'owner'
              AND wm.status = 'active'
          )
        );
        """
    )

    # Workspace members
    op.execute("ALTER TABLE workspace_members ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE workspace_members FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY wm_select ON workspace_members
        FOR SELECT
        USING (
          kivo_is_service('worker')
          OR user_id = kivo_current_user_id()
          OR EXISTS (
            SELECT 1 FROM workspace_members self_m
            WHERE self_m.workspace_id = workspace_members.workspace_id
              AND self_m.user_id = kivo_current_user_id()
              AND self_m.status = 'active'
          )
        );
        """
    )
    op.execute(
        """
        CREATE POLICY wm_insert ON workspace_members
        FOR INSERT
        WITH CHECK (
          -- Allow creator to register themselves as initial owner
          (
            user_id = kivo_current_user_id()
            AND role = 'owner'
            AND EXISTS (
              SELECT 1 FROM workspaces w
              WHERE w.id = workspace_members.workspace_id
                AND w.created_by = kivo_current_user_id()
            )
          )
          OR EXISTS (
            SELECT 1 FROM workspace_members self_m
            WHERE self_m.workspace_id = workspace_members.workspace_id
              AND self_m.user_id = kivo_current_user_id()
              AND self_m.role = 'owner'
              AND self_m.status = 'active'
          )
        );
        """
    )
    op.execute(
        """
        CREATE POLICY wm_modify ON workspace_members
        FOR UPDATE
        USING (
          EXISTS (
            SELECT 1 FROM workspace_members self_m
            WHERE self_m.workspace_id = workspace_members.workspace_id
              AND self_m.user_id = kivo_current_user_id()
              AND self_m.role = 'owner'
              AND self_m.status = 'active'
          )
        );
        """
    )
    op.execute(
        """
        CREATE POLICY wm_delete ON workspace_members
        FOR DELETE
        USING (
          EXISTS (
            SELECT 1 FROM workspace_members self_m
            WHERE self_m.workspace_id = workspace_members.workspace_id
              AND self_m.user_id = kivo_current_user_id()
              AND self_m.role = 'owner'
              AND self_m.status = 'active'
          )
        );
        """
    )

    # All workspace-owned tables get strict SELECT / INSERT / UPDATE / DELETE policies
    for tbl in WORKSPACE_SCOPED_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY {tbl}_select ON {tbl}
            FOR SELECT
            USING (
              kivo_is_service('worker')
              OR EXISTS (
                SELECT 1 FROM workspace_members wm
                WHERE wm.workspace_id = {tbl}.workspace_id
                  AND wm.user_id = kivo_current_user_id()
                  AND wm.status = 'active'
              )
            );
            """
        )
        op.execute(
            f"""
            CREATE POLICY {tbl}_insert ON {tbl}
            FOR INSERT
            WITH CHECK (
              kivo_is_service('worker')
              OR EXISTS (
                SELECT 1 FROM workspace_members wm
                WHERE wm.workspace_id = {tbl}.workspace_id
                  AND wm.user_id = kivo_current_user_id()
                  AND wm.role IN {WRITE_RESTRICTED_ROLES}
                  AND wm.status = 'active'
              )
            );
            """
        )
        op.execute(
            f"""
            CREATE POLICY {tbl}_update ON {tbl}
            FOR UPDATE
            USING (
              kivo_is_service('worker')
              OR EXISTS (
                SELECT 1 FROM workspace_members wm
                WHERE wm.workspace_id = {tbl}.workspace_id
                  AND wm.user_id = kivo_current_user_id()
                  AND wm.role IN {WRITE_RESTRICTED_ROLES}
                  AND wm.status = 'active'
              )
            );
            """
        )
        delete_roles = "('owner')" if tbl in {"sources", "source_versions"} else WRITE_RESTRICTED_ROLES
        op.execute(
            f"""
            CREATE POLICY {tbl}_delete ON {tbl}
            FOR DELETE
            USING (
              kivo_is_service('worker')
              OR EXISTS (
                SELECT 1 FROM workspace_members wm
                WHERE wm.workspace_id = {tbl}.workspace_id
                  AND wm.user_id = kivo_current_user_id()
                  AND wm.role IN {delete_roles}
                  AND wm.status = 'active'
              )
            );
            """
        )

    # Audit events: append-only for members & services; members can read their workspace events
    op.execute("ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE audit_events FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY audit_select ON audit_events
        FOR SELECT
        USING (
          actor_user_id = kivo_current_user_id()
          OR EXISTS (
            SELECT 1 FROM workspace_members wm
            WHERE wm.workspace_id = audit_events.workspace_id
              AND wm.user_id = kivo_current_user_id()
              AND wm.status = 'active'
          )
        );
        """
    )
    op.execute(
        """
        CREATE POLICY audit_insert ON audit_events
        FOR INSERT
        WITH CHECK (
          kivo_is_service('worker')
          OR kivo_is_service('identity_provisioner')
          OR actor_user_id = kivo_current_user_id()
        );
        """
    )

    # Deletion requests: requester only
    op.execute("ALTER TABLE deletion_requests ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE deletion_requests FORCE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY del_req_self ON deletion_requests
        FOR ALL
        USING (requested_by = kivo_current_user_id() OR kivo_is_service('worker'))
        WITH CHECK (requested_by = kivo_current_user_id() OR kivo_is_service('worker'));
        """
    )

    # Grant least privilege to kivo_app if role exists
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'kivo_app') THEN
            GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO kivo_app;
            REVOKE UPDATE, DELETE ON audit_events FROM kivo_app;
          END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    for tbl in WORKSPACE_SCOPED_TABLES:
        op.execute(f"DROP POLICY IF EXISTS {tbl}_select ON {tbl};")
        op.execute(f"DROP POLICY IF EXISTS {tbl}_insert ON {tbl};")
        op.execute(f"DROP POLICY IF EXISTS {tbl}_update ON {tbl};")
        op.execute(f"DROP POLICY IF EXISTS {tbl}_delete ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP INDEX IF EXISTS idx_source_segments_fts;")
    op.execute("DROP POLICY IF EXISTS audit_select ON audit_events;")
    op.execute("DROP POLICY IF EXISTS audit_insert ON audit_events;")
    op.execute("ALTER TABLE audit_events DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS del_req_self ON deletion_requests;")
    op.execute("ALTER TABLE deletion_requests DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS wm_select ON workspace_members;")
    op.execute("DROP POLICY IF EXISTS wm_insert ON workspace_members;")
    op.execute("DROP POLICY IF EXISTS wm_modify ON workspace_members;")
    op.execute("DROP POLICY IF EXISTS wm_delete ON workspace_members;")
    op.execute("ALTER TABLE workspace_members DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS workspaces_select ON workspaces;")
    op.execute("DROP POLICY IF EXISTS workspaces_insert ON workspaces;")
    op.execute("DROP POLICY IF EXISTS workspaces_update ON workspaces;")
    op.execute("DROP POLICY IF EXISTS workspaces_delete ON workspaces;")
    op.execute("ALTER TABLE workspaces DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS consent_self ON consent_records;")
    op.execute("ALTER TABLE consent_records DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS user_prefs_self ON user_preferences;")
    op.execute("ALTER TABLE user_preferences DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP POLICY IF EXISTS users_self_or_provision ON users;")
    op.execute("ALTER TABLE users DISABLE ROW LEVEL SECURITY;")
    op.execute("DROP FUNCTION IF EXISTS kivo_is_service(text);")
    op.execute("DROP FUNCTION IF EXISTS kivo_current_user_id();")
