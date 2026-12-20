from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from kivo_api.core.database import Base
from kivo_api.models.types import (
    EmbeddingVector,
    JSONType,
    PortableUUID,
    TimestampMixin,
    new_uuid,
    utcnow,
)


class Source(Base, TimestampMixin):
    __tablename__ = "sources"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    created_by: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending_upload", nullable=False)
    rights_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rights_basis: Mapped[str] = mapped_column(String(64), default="user_uploaded", nullable=False)
    retention_state: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    __table_args__ = (
        CheckConstraint("source_type IN ('pdf', 'docx', 'pptx')", name="ck_sources_type"),
        CheckConstraint(
            "status IN ('pending_upload', 'queued', 'processing', 'verifying', "
            "'ready', 'partial', 'failed', 'quarantined', 'deleting', 'deleted')",
            name="ck_sources_status",
        ),
        Index("idx_sources_ws_created", "workspace_id", "created_at"),
    )


class SourceVersion(Base, TimestampMixin):
    __tablename__ = "source_versions"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    object_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    parser_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    extraction_quality: Mapped[float | None] = mapped_column(Float, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    warnings_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("source_id", "version_number", name="uq_source_version_num"),
        CheckConstraint(
            "extraction_status IN ('pending', 'processing', 'ready', 'partial', 'failed', 'quarantined')",
            name="ck_sv_status",
        ),
        Index("idx_sv_workspace_source", "workspace_id", "source_id"),
    )


class SourceSegment(Base):
    __tablename__ = "source_segments"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    source_version_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("source_versions.id", ondelete="CASCADE"), nullable=False
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    segment_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    slide_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    table_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extraction_quality: Mapped[float | None] = mapped_column(Float, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(1536), nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    embedding_dim: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("source_version_id", "ordinal", name="uq_segment_version_ordinal"),
        CheckConstraint(
            "segment_type IN ('PARAGRAPH', 'HEADING', 'TABLE', 'SLIDE', 'CELL_RANGE', 'IMAGE_REGION')",
            name="ck_segment_type",
        ),
        Index("idx_segments_ws_source", "workspace_id", "source_id", "ordinal"),
    )


class IngestionJob(Base, TimestampMixin):
    __tablename__ = "ingestion_jobs"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    source_version_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("source_versions.id", ondelete="CASCADE"), nullable=False
    )
    requested_by: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", nullable=False)
    stage: Mapped[str] = mapped_column(String(64), default="queued", nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    warnings_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("workspace_id", "idempotency_key", name="uq_job_ws_idem"),
        CheckConstraint(
            "status IN ('QUEUED', 'PROCESSING', 'VERIFYING', 'READY', 'PARTIAL', 'FAILED', 'CANCELLED', 'EXPIRED')",
            name="ck_ingestion_job_status",
        ),
        Index("idx_jobs_ws_status", "workspace_id", "status", "created_at"),
    )


class SourcePermission(Base, TimestampMixin):
    __tablename__ = "source_permissions"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    source_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    principal_user_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    scope: Mapped[str] = mapped_column(String(32), default="workspace", nullable=False)
    can_read: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_ai_use: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_export: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint("scope IN ('workspace', 'user')", name="ck_sp_scope"),
        Index("idx_sp_ws_source", "workspace_id", "source_id"),
    )
