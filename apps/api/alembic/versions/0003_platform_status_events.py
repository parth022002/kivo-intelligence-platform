"""Add non-PII, non-RLS platform_status_events table for Neon Realtime live status.

Neon Realtime rejects tables with PostgreSQL Row-Level Security enabled
(`unsupported query: row security`). KIVO keeps FORCE RLS on all user/workspace
tables per KSS-009–012, and exposes ONLY non-sensitive operational status rows
through this dedicated table.

Revision ID: 0003_platform_status_events
Revises: 0002_rls_and_fts
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_platform_status_events"
down_revision: str | None = "0002_rls_and_fts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS platform_status_events (
          id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
          event_type TEXT NOT NULL,
          status TEXT NOT NULL,
          created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute("DROP TABLE IF EXISTS platform_status_events;")
