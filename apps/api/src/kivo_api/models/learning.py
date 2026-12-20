from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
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
from kivo_api.models.types import JSONType, PortableUUID, TimestampMixin, new_uuid, utcnow


class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    created_by: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    course_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    level: Mapped[str] = mapped_column(String(64), default="postgraduate", nullable=False)
    goal: Mapped[str] = mapped_column(String(64), default="learn_subject", nullable=False)
    target_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(32), default="en", nullable=False)
    weekly_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    university_course_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_ids_json: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)

    __table_args__ = (
        CheckConstraint(
            "goal IN ('learn_subject', 'prepare_exam', 'understand_course')",
            name="ck_subjects_goal",
        ),
        CheckConstraint("status IN ('active', 'completed', 'archived')", name="ck_subjects_status"),
        Index("idx_subjects_ws", "workspace_id", "created_at"),
    )


class LearningOutcome(Base, TimestampMixin):
    __tablename__ = "learning_outcomes"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="user_entered", nullable=False)
    source_segment_ids_json: Mapped[list[str]] = mapped_column(
        JSONType, default=list, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "provenance IN ('source_derived', 'user_entered', 'inferred')",
            name="ck_lo_provenance",
        ),
    )


class Topic(Base, TimestampMixin):
    __tablename__ = "topics"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    parent_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="inferred", nullable=False)
    syllabus_importance: Mapped[float | None] = mapped_column(Float, nullable=True)
    learner_interest: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_segment_ids_json: Mapped[list[str]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    is_inferred: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    priority_override: Mapped[int | None] = mapped_column(Integer, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "provenance IN ('source_derived', 'user_entered', 'inferred')",
            name="ck_topics_provenance",
        ),
        Index("idx_topics_ws_subject", "workspace_id", "subject_id", "sort_order"),
    )


class TopicEdge(Base):
    __tablename__ = "topic_edges"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    source_topic_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    target_topic_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    edge_type: Mapped[str] = mapped_column(String(32), nullable=False)
    provenance: Mapped[str] = mapped_column(String(32), default="inferred", nullable=False)
    is_inferred: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "edge_type IN ('contains', 'prerequisite_of', 'related_to')",
            name="ck_topic_edge_type",
        ),
        UniqueConstraint(
            "source_topic_id", "target_topic_id", "edge_type", name="uq_topic_edge"
        ),
    )


class Question(Base, TimestampMixin):
    __tablename__ = "questions"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    expected_answer: Mapped[str] = mapped_column(Text, nullable=False)
    accepted_variants_json: Mapped[list[str]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty_label: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    source_segment_ids_json: Mapped[list[str]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    validation_status: Mapped[str] = mapped_column(String(32), default="DRAFT", nullable=False)
    validation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    flag_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "question_type IN ('mcq', 'recall', 'short_answer', 'application', 'numerical')",
            name="ck_question_type",
        ),
        CheckConstraint(
            "validation_status IN ('DRAFT', 'VALIDATING', 'APPROVED', 'REJECTED', 'NEEDS_REVIEW')",
            name="ck_question_validation",
        ),
        Index("idx_questions_ws_subject", "workspace_id", "subject_id", "validation_status"),
    )


class QuestionOption(Base):
    __tablename__ = "question_options"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(8), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class DiagnosticSession(Base, TimestampMixin):
    __tablename__ = "diagnostic_sessions"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="in_progress", nullable=False)
    question_ids_json: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress', 'completed', 'skipped', 'paused')",
            name="ck_diag_status",
        ),
    )


class Attempt(Base):
    """Immutable practice/diagnostic attempt record (KIV-LRN-008)."""

    __tablename__ = "attempts"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    question_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    session_key: Mapped[str] = mapped_column(String(64), nullable=False)
    diagnostic_session_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("diagnostic_sessions.id", ondelete="SET NULL"), nullable=True
    )
    is_delayed_recall: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_application: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_response: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    valid_for_scoring: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    feedback_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("confidence IN ('low', 'medium', 'high')", name="ck_attempt_conf"),
        Index("idx_attempts_ws_user_topic", "workspace_id", "user_id", "topic_id", "created_at"),
    )


class Misconception(Base, TimestampMixin):
    __tablename__ = "misconceptions"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    attempt_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("attempts.id", ondelete="SET NULL"), nullable=True
    )
    tag_code: Mapped[str] = mapped_column(String(40), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    classifier_version: Mapped[str] = mapped_column(String(32), default="v1.0", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="provisional", nullable=False)

    __table_args__ = (
        CheckConstraint(
            "tag_code IN ('CONCEPT_GAP', 'PROCEDURE_ERROR', 'CALCULATION_ERROR', "
            "'QUESTION_MISREAD', 'EVIDENCE_GAP', 'TRANSFER_GAP', 'CARELESS_EXECUTION')",
            name="ck_misconception_code",
        ),
        CheckConstraint(
            "status IN ('provisional', 'confirmed', 'dismissed', 'resolved')",
            name="ck_misconception_status",
        ),
    )


class ReviewItem(Base, TimestampMixin):
    __tablename__ = "review_items"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    interval_days: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reason: Mapped[str] = mapped_column(String(255), default="Scheduled spaced review", nullable=False)
    scheduler_rule_version: Mapped[str] = mapped_column(String(32), default="v1.0", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="due", nullable=False)
    history_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONType, default=list, nullable=False)

    __table_args__ = (
        CheckConstraint("status IN ('due', 'snoozed', 'completed', 'removed')", name="ck_review_status"),
        Index("idx_reviews_ws_user_due", "workspace_id", "user_id", "status", "due_at"),
    )


class TutorSession(Base, TimestampMixin):
    __tablename__ = "tutor_sessions"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    mode: Mapped[str] = mapped_column(String(32), default="TUTOR", nullable=False)
    depth: Mapped[str] = mapped_column(String(32), default="STANDARD", nullable=False)
    source_scope_ids_json: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "mode IN ('TUTOR', 'GUIDED', 'WORKED_EXAMPLE', 'DIRECT')", name="ck_tutor_mode"
        ),
        CheckConstraint("depth IN ('CONCISE', 'STANDARD', 'DEEP')", name="ck_tutor_depth"),
    )


class TutorTurn(Base):
    __tablename__ = "tutor_turns"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    session_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("tutor_sessions.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    response_type: Mapped[str] = mapped_column(String(32), default="MESSAGE", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citations_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    evidence_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", nullable=False)
    direct_answer_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ai_run_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("ai_runs.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="ck_turn_role"),
        Index("idx_tutor_turns_session", "session_id", "created_at"),
    )


class ApplicationTask(Base, TimestampMixin):
    __tablename__ = "application_tasks"

    id: Mapped[UUID] = mapped_column(PortableUUID(), primary_key=True, default=new_uuid)
    workspace_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[UUID | None] = mapped_column(
        PortableUUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[UUID] = mapped_column(
        PortableUUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    user_solution: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_segment_ids_json: Mapped[list[str]] = mapped_column(
        JSONType, default=list, nullable=False
    )
    feedback_json: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="draft", nullable=False)
