from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from kivo_api.core.database import Base
from kivo_api.models.types import PortableUUID, TimestampMixin, new_uuid, utcnow


class Claim(Base, TimestampMixin):
    __tablename__ = "claims"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    artifact_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("artifacts.id", ondelete="SET NULL"), nullable=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", nullable=False)
    created_by_kind: Mapped[str] = mapped_column(String(16), default="MODEL", nullable=False)
    created_by_user_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    ai_run_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("ai_runs.id", ondelete="SET NULL"), nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "claim_type IN ('DIRECT_FACT', 'INFERENCE', 'ASSUMPTION', 'RECOMMENDATION')",
            name="ck_claim_type",
        ),
        CheckConstraint(
            "evidence_status IN ('DIRECTLY_SUPPORTED', 'INFERRED', 'EXTERNAL_EVIDENCE', "
            "'CONFLICTING', 'UNVERIFIED', 'ASSUMPTION', 'RECOMMENDATION', 'PARTIALLY_SUPPORTED')",
            name="ck_claim_ev_status",
        ),
        CheckConstraint("created_by_kind IN ('USER', 'MODEL')", name="ck_claim_creator"),
        Index("idx_claims_workspace", "workspace_id", "created_at"),
    )


class ClaimEvidence(Base):
    __tablename__ = "claim_evidence"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    claim_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("claims.id", ondelete="CASCADE"), nullable=False
    )
    segment_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("source_segments.id", ondelete="CASCADE"), nullable=False
    )
    relation: Mapped[str] = mapped_column(String(32), default="SUPPORTS", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "relation IN ('SUPPORTS', 'QUALIFIES', 'CONTRADICTS')", name="ck_ce_relation"
        ),
        CheckConstraint(
            "verification_status IN ('PENDING', 'VERIFIED', 'REJECTED')",
            name="ck_ce_verification",
        ),
        Index("idx_ce_ws_claim", "workspace_id", "claim_id"),
        Index("idx_ce_segment", "segment_id"),
    )
