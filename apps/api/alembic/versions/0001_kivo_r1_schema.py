"""Initial KIVO Release 1 schema aligned with PDRD v1.0.

Revision ID: 0001_kivo_r1_schema
Revises:
Create Date: 2026-12-20
"""

from collections.abc import Sequence

from alembic import op

from kivo_api.core.database import Base
import kivo_api.models  # noqa: F401

revision: str = "0001_kivo_r1_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
