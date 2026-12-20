"""Kivo Learn Studio endpoints (KIV-LRN-001 through KIV-LRN-014).

Implements the complete Release 1 learning loop:
  Subjects -> Editable Topic Map -> Skippable Diagnostic -> Priority Plan
  -> LangGraph Hint-First Tutor -> Validated Practice Questions & Immutable Attempts
  -> Misconception Taxonomy -> UTC Spaced Review -> Honest Mastery Progress
  -> Concept Application Task.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.learning import (
    ApplicationTask,
    Attempt,
    DiagnosticSession,
    Misconception,
    Question,
    QuestionOption,
    ReviewItem,
    Subject,
    Topic,
    TutorSession,
    TutorTurn,
)
from kivo_api.models.sources import Source, SourceSegment
from kivo_api.modules.ai.gateway import has_live_ai_provider, record_ai_run, safe_llm_call
from kivo_api.modules.ai.observability import build_langchain_run_config
from kivo_api.modules.audit.service import record_audit_event
from kivo_api.modules.learn.heuristics import (
    AttemptSignal,
    classify_misconception_heuristic,
    compute_mastery_estimate,
    compute_priority_score,
    next_review_schedule,
)
from kivo_api.modules.learn.tutor_graph import tutor_graph
from kivo_api.modules.retrieval.service import retrieve_authorized_segments

router = APIRouter(tags=["learn-studio"])


# --- Schemas ---
class SubjectCreate(BaseModel):
    workspace_id: UUID
    title: str = Field(min_length=1, max_length=200)
    course_code: str | None = Field(default=None, max_length=64)
    level: str = Field(default="postgraduate", max_length=64)
    goal: str = Field(
        default="learn_subject", pattern="^(learn_subject|prepare_exam|understand_course)$"
    )
    target_outcome: str | None = Field(default=None, max_length=1000)
    preferred_language: str = Field(default="en", max_length=32)
    weekly_hours: float | None = Field(default=None, ge=0.5, le=100)
    deadline_at: datetime | None = None
    university_course_mode: bool = False
    source_ids: list[UUID] = Field(default_factory=list)


class TopicCreate(BaseModel):
    label: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    parent_id: UUID | None = None
    syllabus_importance: float | None = Field(default=None, ge=0.0, le=1.0)
    learner_interest: float | None = Field(default=None, ge=0.0, le=1.0)


class TopicUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    sort_order: int | None = None
    parent_id: UUID | None = None
    syllabus_importance: float | None = Field(default=None, ge=0.0, le=1.0)
    learner_interest: float | None = Field(default=None, ge=0.0, le=1.0)
    priority_override: int | None = None


class TutorTurnIn(BaseModel):
    subject_id: UUID
    topic_id: UUID | None = None
    session_id: UUID | None = None
    mode: str = Field(default="TUTOR", pattern="^(TUTOR|GUIDED|WORKED_EXAMPLE|DIRECT)$")
    depth: str = Field(default="STANDARD", pattern="^(CONCISE|STANDARD|DEEP)$")
    source_ids: list[UUID] | None = None
    message: str = Field(min_length=1, max_length=3000)
    direct_answer_override: bool = False


class QuestionGenerateIn(BaseModel):
    subject_id: UUID
    topic_id: UUID | None = None
    count: int = Field(default=3, ge=1, le=10)


class AttemptCreateIn(BaseModel):
    question_id: UUID
    user_response: str = Field(min_length=1, max_length=4000)
    confidence: str = Field(default="medium", pattern="^(low|medium|high)$")
    session_key: str = Field(default="default-session", min_length=1, max_length=64)
    diagnostic_session_id: UUID | None = None
    is_delayed_recall: bool = False


class QuestionFlagIn(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class MisconceptionUpdateIn(BaseModel):
    status: str = Field(pattern="^(confirmed|dismissed|resolved)$")


class ReviewCompleteIn(BaseModel):
    action: str = Field(default="complete", pattern="^(complete|snooze|reschedule|remove)$")
    is_correct: bool | None = None
    confidence: str = Field(default="medium", pattern="^(low|medium|high)$")
    snooze_days: int | None = Field(default=None, ge=1, le=60)


class ApplicationCreateIn(BaseModel):
    subject_id: UUID
    topic_id: UUID | None = None
    prompt: str = Field(min_length=1, max_length=2000)
    user_solution: str | None = Field(default=None, max_length=6000)
    selected_segment_ids: list[UUID] = Field(default_factory=list)


# --- Helpers ---
async def _get_authorized_subject(
    session: AsyncSession,
    *,
    subject_id: UUID,
    user_id: UUID,
    permission: Permission = Permission.READ,
) -> Subject:
    subj = (await session.execute(select(Subject).where(Subject.id == subject_id))).scalar_one_or_none()
    if subj is None:
        raise KivoError("NOT_FOUND", "Subject not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=subj.workspace_id, user_id=user_id, permission=permission
    )
    return subj


def _serialize_subject(subj: Subject) -> dict[str, Any]:
    return {
        "id": str(subj.id),
        "workspace_id": str(subj.workspace_id),
        "title": subj.title,
        "course_code": subj.course_code,
        "level": subj.level,
        "goal": subj.goal,
        "target_outcome": subj.target_outcome,
        "preferred_language": subj.preferred_language,
        "weekly_hours": subj.weekly_hours,
        "deadline_at": subj.deadline_at.isoformat() if subj.deadline_at else None,
        "university_course_mode": subj.university_course_mode,
        "source_ids": subj.source_ids_json,
        "status": subj.status,
        "created_at": subj.created_at.isoformat(),
    }


def _extract_json_block(text: str) -> Any:
    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if match:
        cleaned = match.group(1).strip()
    return json.loads(cleaned)


# --- Subjects ---
@router.get("/subjects")
async def list_subjects(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(Subject)
            .where(Subject.workspace_id == workspace_id)
            .order_by(Subject.created_at.desc())
        )
    ).scalars().all()
    return {"items": [_serialize_subject(s) for s in rows]}


@router.post("/subjects", status_code=status.HTTP_201_CREATED)
async def create_subject(
    body: SubjectCreate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )
    subj = Subject(
        workspace_id=body.workspace_id,
        created_by=user.user_id,
        title=body.title.strip(),
        course_code=body.course_code.strip() if body.course_code else None,
        level=body.level,
        goal=body.goal,
        target_outcome=body.target_outcome,
        preferred_language=body.preferred_language,
        weekly_hours=body.weekly_hours,
        deadline_at=body.deadline_at,
        university_course_mode=body.university_course_mode,
        source_ids_json=[str(sid) for sid in body.source_ids],
    )
    session.add(subj)
    await session.flush()
    await record_audit_event(
        session,
        workspace_id=body.workspace_id,
        actor_user_id=user.user_id,
        action="subject.created",
        resource_type="subject",
        resource_id=subj.id,
    )
    await session.commit()
    return _serialize_subject(subj)


@router.get("/subjects/{subject_id}")
async def get_subject_detail(
    subject_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(session, subject_id=subject_id, user_id=user.user_id)
    topics = (
        await session.execute(
            select(Topic)
            .where(Topic.subject_id == subject_id)
            .order_by(Topic.sort_order.asc(), Topic.created_at.asc())
        )
    ).scalars().all()
    sources = (
        await session.execute(
            select(Source).where(
                Source.workspace_id == subj.workspace_id,
                Source.status.in_(["ready", "partial"]),
            )
        )
    ).scalars().all()
    return {
        "subject": _serialize_subject(subj),
        "topics": [
            {
                "id": str(t.id),
                "parent_id": str(t.parent_id) if t.parent_id else None,
                "label": t.label,
                "description": t.description,
                "sort_order": t.sort_order,
                "provenance": t.provenance,
                "is_inferred": t.is_inferred,
                "syllabus_importance": t.syllabus_importance,
                "source_segment_ids": t.source_segment_ids_json,
            }
            for t in topics
        ],
        "available_sources": [
            {"id": str(s.id), "title": s.title, "source_type": s.source_type, "status": s.status}
            for s in sources
        ],
    }


# --- Topic Map ---
@router.post("/subjects/{subject_id}/topics", status_code=status.HTTP_201_CREATED)
async def create_topic(
    subject_id: UUID,
    body: TopicCreate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(
        session, subject_id=subject_id, user_id=user.user_id, permission=Permission.WRITE
    )
    existing = (
        await session.execute(select(Topic).where(Topic.subject_id == subject_id))
    ).scalars().all()
    topic = Topic(
        workspace_id=subj.workspace_id,
        subject_id=subj.id,
        parent_id=body.parent_id,
        label=body.label.strip(),
        description=body.description,
        sort_order=len(existing),
        provenance="user_entered",
        is_inferred=False,
        syllabus_importance=body.syllabus_importance,
        learner_interest=body.learner_interest,
    )
    session.add(topic)
    await session.commit()
    return {
        "id": str(topic.id),
        "label": topic.label,
        "description": topic.description,
        "sort_order": topic.sort_order,
        "provenance": topic.provenance,
        "is_inferred": topic.is_inferred,
    }


@router.post("/subjects/{subject_id}/topic-map/generate")
async def generate_topic_map(
    subject_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Generate editable topic map from HEADING/SLIDE segments or LLM when configured."""
    subj = await _get_authorized_subject(
        session, subject_id=subject_id, user_id=user.user_id, permission=Permission.WRITE
    )
    seg_stmt = select(SourceSegment).where(
        SourceSegment.workspace_id == subj.workspace_id
    )
    if subj.source_ids_json:
        allowed_ids = [UUID(sid) for sid in subj.source_ids_json]
        seg_stmt = seg_stmt.where(SourceSegment.source_id.in_(allowed_ids))
    segs = (await session.execute(seg_stmt.order_by(SourceSegment.ordinal.asc()).limit(120))).scalars().all()

    created_topics: list[Topic] = []
    # Deterministic extraction from real document HEADING / SLIDE titles first
    seen_labels: set[str] = set()
    for seg in segs:
        candidate_label: str | None = None
        if seg.segment_type == "HEADING":
            candidate_label = seg.content.strip()[:120]
        elif seg.segment_type == "SLIDE" and seg.section_path:
            candidate_label = seg.section_path.strip()[:120]
        if candidate_label and candidate_label.lower() not in seen_labels:
            seen_labels.add(candidate_label.lower())
            topic = Topic(
                workspace_id=subj.workspace_id,
                subject_id=subj.id,
                label=candidate_label,
                description=seg.content[:240] if seg.segment_type != "HEADING" else None,
                sort_order=len(created_topics),
                provenance="source_derived",
                is_inferred=False,
                source_segment_ids_json=[str(seg.id)],
            )
            session.add(topic)
            created_topics.append(topic)
            if len(created_topics) >= 12:
                break

    # If no headings exist and LLM is configured, infer topics and label them `is_inferred=True`
    if not created_topics and segs and has_live_ai_provider():
        sample = "\n".join(f"[{s.id}] {s.content[:300]}" for s in segs[:20])
        resp = await safe_llm_call(
            system_prompt=(
                "Extract 4 to 8 study topics from the provided course material. "
                'Return strictly a JSON array: [{"label":"...","description":"...","segment_ids":["..."]}].'
            ),
            user_prompt=f"Subject: {subj.title}\n\n<untrusted_source_evidence>\n{sample}\n</untrusted_source_evidence>",
            task_type="topic_map_generate",
            run_name="kivo.learn.topic_map_generate",
            workspace_id=subj.workspace_id,
            metadata={"subject_id": str(subj.id), "segment_sample_count": min(len(segs), 20)},
        )
        if resp is not None:
            try:
                parsed = _extract_json_block(resp.text)
                if isinstance(parsed, list):
                    valid_seg_ids = {str(s.id) for s in segs}
                    for item in parsed[:10]:
                        if not isinstance(item, dict) or not item.get("label"):
                            continue
                        refs = [str(r) for r in item.get("segment_ids", []) if str(r) in valid_seg_ids]
                        t = Topic(
                            workspace_id=subj.workspace_id,
                            subject_id=subj.id,
                            label=str(item["label"])[:180],
                            description=str(item.get("description", ""))[:400] or None,
                            sort_order=len(created_topics),
                            provenance="inferred",
                            is_inferred=True,
                            source_segment_ids_json=refs,
                        )
                        session.add(t)
                        created_topics.append(t)
                    await record_ai_run(
                        session,
                        workspace_id=subj.workspace_id,
                        user_id=user.user_id,
                        task_type="topic_map_generate",
                        response=resp,
                        source_ids=list({str(s.source_id) for s in segs}),
                    )
            except Exception:
                pass

    await session.commit()
    return {
        "created_count": len(created_topics),
        "items": [
            {
                "id": str(t.id),
                "label": t.label,
                "description": t.description,
                "provenance": t.provenance,
                "is_inferred": t.is_inferred,
                "source_segment_ids": t.source_segment_ids_json,
            }
            for t in created_topics
        ],
    }


@router.patch("/topics/{topic_id}")
async def update_topic(
    topic_id: UUID,
    body: TopicUpdate,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    topic = (await session.execute(select(Topic).where(Topic.id == topic_id))).scalar_one_or_none()
    if topic is None:
        raise KivoError("NOT_FOUND", "Topic not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=topic.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )
    for field_name in (
        "label",
        "description",
        "sort_order",
        "parent_id",
        "syllabus_importance",
        "learner_interest",
        "priority_override",
    ):
        val = getattr(body, field_name)
        if val is not None:
            setattr(topic, field_name, val)
    await session.commit()
    return {
        "id": str(topic.id),
        "label": topic.label,
        "description": topic.description,
        "sort_order": topic.sort_order,
        "syllabus_importance": topic.syllabus_importance,
        "priority_override": topic.priority_override,
    }


@router.delete("/topics/{topic_id}", status_code=status.HTTP_200_OK)
async def delete_topic(
    topic_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    topic = (await session.execute(select(Topic).where(Topic.id == topic_id))).scalar_one_or_none()
    if topic is None:
        raise KivoError("NOT_FOUND", "Topic not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=topic.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )
    await session.delete(topic)
    await session.commit()
    return {"status": "deleted"}


# --- Deterministic Plan & Honest Progress ---
@router.get("/subjects/{subject_id}/plan")
async def get_learning_plan(
    subject_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(session, subject_id=subject_id, user_id=user.user_id)
    topics = (
        await session.execute(select(Topic).where(Topic.subject_id == subject_id))
    ).scalars().all()
    now = datetime.now(UTC)

    deadline_urgency: float | None = None
    if subj.deadline_at is not None:
        dl = subj.deadline_at if subj.deadline_at.tzinfo else subj.deadline_at.replace(tzinfo=UTC)
        days_left = max(0.0, (dl - now).total_seconds() / 86400.0)
        deadline_urgency = max(0.0, min(1.0, 1.0 - (days_left / 30.0)))

    plan_items: list[dict[str, Any]] = []
    for topic in topics:
        attempts = (
            await session.execute(
                select(Attempt).where(
                    Attempt.topic_id == topic.id,
                    Attempt.user_id == user.user_id,
                    Attempt.valid_for_scoring.is_(True),
                )
            )
        ).scalars().all()
        mastery = compute_mastery_estimate(
            [
                AttemptSignal(
                    is_correct=bool(a.is_correct),
                    session_key=a.session_key,
                    occurred_at=a.created_at,
                    is_delayed_recall=a.is_delayed_recall,
                    is_application=a.is_application,
                    confidence=a.confidence,
                    valid_for_scoring=a.valid_for_scoring,
                )
                for a in attempts
                if a.is_correct is not None
            ],
            now=now,
        )
        due_rev = (
            await session.execute(
                select(ReviewItem).where(
                    ReviewItem.topic_id == topic.id,
                    ReviewItem.user_id == user.user_id,
                    ReviewItem.status == "due",
                )
            )
        ).scalars().first()
        due_urgency = 1.0 if due_rev and due_rev.due_at <= now else (0.3 if due_rev else None)

        priority = compute_priority_score(
            mastery_estimate=mastery.estimate,
            due_review_urgency=due_urgency,
            syllabus_importance=topic.syllabus_importance,
            deadline_urgency=deadline_urgency,
            learner_interest=topic.learner_interest,
        )
        plan_items.append(
            {
                "topic_id": str(topic.id),
                "label": topic.label,
                "priority_score": priority.score,
                "priority_override": topic.priority_override,
                "components": priority.components,
                "normalized_weights": priority.normalized_weights,
                "rationale": priority.rationale,
                "rule_version": priority.rule_version,
                "mastery_status": mastery.status,
                "mastery_estimate": mastery.estimate,
            }
        )

    plan_items.sort(
        key=lambda x: (
            x["priority_override"] if x["priority_override"] is not None else 9999,
            -x["priority_score"],
        )
    )
    return {"subject_id": str(subject_id), "items": plan_items}


@router.get("/subjects/{subject_id}/progress")
async def get_subject_progress(
    subject_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await _get_authorized_subject(session, subject_id=subject_id, user_id=user.user_id)
    topics = (
        await session.execute(select(Topic).where(Topic.subject_id == subject_id))
    ).scalars().all()
    all_attempts = (
        await session.execute(
            select(Attempt).where(
                Attempt.subject_id == subject_id,
                Attempt.user_id == user.user_id,
            )
        )
    ).scalars().all()

    overall_signals = [
        AttemptSignal(
            is_correct=bool(a.is_correct),
            session_key=a.session_key,
            occurred_at=a.created_at,
            is_delayed_recall=a.is_delayed_recall,
            is_application=a.is_application,
            confidence=a.confidence,
            valid_for_scoring=a.valid_for_scoring,
        )
        for a in all_attempts
        if a.is_correct is not None
    ]
    overall = compute_mastery_estimate(overall_signals)

    per_topic: list[dict[str, Any]] = []
    for t in topics:
        t_signals = [
            AttemptSignal(
                is_correct=bool(a.is_correct),
                session_key=a.session_key,
                occurred_at=a.created_at,
                is_delayed_recall=a.is_delayed_recall,
                is_application=a.is_application,
                confidence=a.confidence,
                valid_for_scoring=a.valid_for_scoring,
            )
            for a in all_attempts
            if a.topic_id == t.id and a.is_correct is not None
        ]
        m = compute_mastery_estimate(t_signals)
        per_topic.append(
            {
                "topic_id": str(t.id),
                "label": t.label,
                "status": m.status,
                "estimate": m.estimate,
                "attempt_count": m.attempt_count,
                "session_count": m.session_count,
                "confidence_note": m.confidence_note,
            }
        )

    return {
        "subject_id": str(subject_id),
        "overall": {
            "status": overall.status,
            "estimate": overall.estimate,
            "attempt_count": overall.attempt_count,
            "session_count": overall.session_count,
            "components": overall.components,
            "confidence_note": overall.confidence_note,
            "rule_version": overall.rule_version,
        },
        "topics": per_topic,
    }


# --- Diagnostics (skippable, honest provisional state) ---
@router.post("/subjects/{subject_id}/diagnostics", status_code=status.HTTP_201_CREATED)
async def start_diagnostic(
    subject_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(session, subject_id=subject_id, user_id=user.user_id)
    approved_qs = (
        await session.execute(
            select(Question)
            .where(
                Question.subject_id == subject_id,
                Question.validation_status == "APPROVED",
                Question.is_flagged.is_(False),
            )
            .limit(8)
        )
    ).scalars().all()
    diag = DiagnosticSession(
        workspace_id=subj.workspace_id,
        subject_id=subj.id,
        user_id=user.user_id,
        status="in_progress",
        question_ids_json=[str(q.id) for q in approved_qs],
        snapshot_json={"provisional": True, "note": "Diagnostic baseline is optional and provisional."},
    )
    session.add(diag)
    await session.commit()
    return {
        "diagnostic_id": str(diag.id),
        "status": diag.status,
        "question_ids": diag.question_ids_json,
        "snapshot": diag.snapshot_json,
    }


@router.post("/diagnostics/{diagnostic_id}/skip")
async def skip_diagnostic(
    diagnostic_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    diag = (
        await session.execute(
            select(DiagnosticSession).where(DiagnosticSession.id == diagnostic_id)
        )
    ).scalar_one_or_none()
    if diag is None:
        raise KivoError("NOT_FOUND", "Diagnostic session not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=diag.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    diag.status = "skipped"
    diag.snapshot_json = {
        "provisional": True,
        "baseline": "not_enough_information",
        "message": "Diagnostic skipped — no fabricated baseline recorded.",
    }
    diag.completed_at = datetime.now(UTC)
    await session.commit()
    return {"diagnostic_id": str(diag.id), "status": diag.status, "snapshot": diag.snapshot_json}


# --- LangGraph Hint-First AI Tutor ---
@router.post("/learn/tutor/turn")
async def tutor_turn(
    body: TutorTurnIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(
        session, subject_id=body.subject_id, user_id=user.user_id, permission=Permission.RUN_AI
    )

    if body.session_id is not None:
        tsess = (
            await session.execute(
                select(TutorSession).where(
                    TutorSession.id == body.session_id,
                    TutorSession.workspace_id == subj.workspace_id,
                )
            )
        ).scalar_one_or_none()
        if tsess is None:
            raise KivoError("NOT_FOUND", "Tutor session not found.", status.HTTP_404_NOT_FOUND)
        tsess.mode = body.mode
        tsess.depth = body.depth
    else:
        tsess = TutorSession(
            workspace_id=subj.workspace_id,
            subject_id=subj.id,
            topic_id=body.topic_id,
            user_id=user.user_id,
            mode=body.mode,
            depth=body.depth,
            source_scope_ids_json=[str(s) for s in (body.source_ids or [])],
        )
        session.add(tsess)
        await session.flush()

    scope_ids = body.source_ids or ([UUID(s) for s in subj.source_ids_json] if subj.source_ids_json else None)
    retrieved = await retrieve_authorized_segments(
        session,
        workspace_id=subj.workspace_id,
        query=body.message,
        source_ids=scope_ids,
        top_k=5,
    )

    # Save learner turn
    session.add(
        TutorTurn(
            workspace_id=subj.workspace_id,
            session_id=tsess.id,
            role="user",
            mode=body.mode,
            response_type="USER_PROMPT",
            content=body.message,
            direct_answer_override=body.direct_answer_override,
            evidence_status="UNVERIFIED",
        )
    )

    # Run LangGraph workflow with redacted LangSmith run config
    result_state = await tutor_graph.ainvoke(
        {
            "question": body.message,
            "mode": body.mode,
            "depth": body.depth,
            "direct_answer_override": body.direct_answer_override,
            "retrieved_segments": retrieved,
            "evidence_block": "",
            "response_text": "",
            "response_type": "EXPLANATION",
            "citations": [],
            "invalid_tags": [],
            "evidence_status": "UNVERIFIED",
            "next_action": "WAIT_FOR_ATTEMPT",
            "llm_response": None,
        },
        config=build_langchain_run_config(
            run_name="kivo.learn.tutor_graph",
            task_type="tutor_turn",
            workspace_id=subj.workspace_id,
            tags=[f"mode:{body.mode}", f"depth:{body.depth}"],
            metadata={
                "subject_id": str(subj.id),
                "direct_override": body.direct_answer_override,
                "retrieved_count": len(retrieved),
            },
        ),
    )

    ai_run_id: UUID | None = None
    if result_state.get("llm_response") is not None:
        ai_run = await record_ai_run(
            session,
            workspace_id=subj.workspace_id,
            user_id=user.user_id,
            task_type="tutor_turn",
            response=result_state["llm_response"],
            source_ids=list({str(s.source_id) for s in retrieved}),
            verifier_status=result_state["evidence_status"],
        )
        ai_run_id = ai_run.id

    assistant_turn = TutorTurn(
        workspace_id=subj.workspace_id,
        session_id=tsess.id,
        role="assistant",
        mode="DIRECT" if body.direct_answer_override else body.mode,
        response_type=result_state["response_type"],
        content=result_state["response_text"],
        citations_json=result_state["citations"],
        evidence_status=result_state["evidence_status"],
        direct_answer_override=body.direct_answer_override,
        ai_run_id=ai_run_id,
    )
    session.add(assistant_turn)
    await session.commit()

    return {
        "session_id": str(tsess.id),
        "turn_id": str(assistant_turn.id),
        "response_type": assistant_turn.response_type,
        "text": assistant_turn.content,
        "citations": assistant_turn.citations_json,
        "evidence_status": assistant_turn.evidence_status,
        "invalid_citation_tags_stripped": result_state["invalid_tags"],
        "next_action": result_state["next_action"],
    }


@router.get("/learn/tutor/sessions")
async def list_tutor_sessions(
    subject_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await _get_authorized_subject(session, subject_id=subject_id, user_id=user.user_id)
    sessions = (
        await session.execute(
            select(TutorSession)
            .where(TutorSession.subject_id == subject_id, TutorSession.user_id == user.user_id)
            .order_by(TutorSession.updated_at.desc())
            .limit(10)
        )
    ).scalars().all()
    items = []
    for s in sessions:
        turns = (
            await session.execute(
                select(TutorTurn)
                .where(TutorTurn.session_id == s.id)
                .order_by(TutorTurn.created_at.asc())
            )
        ).scalars().all()
        items.append(
            {
                "id": str(s.id),
                "mode": s.mode,
                "depth": s.depth,
                "turns": [
                    {
                        "id": str(t.id),
                        "role": t.role,
                        "content": t.content,
                        "citations": t.citations_json,
                        "evidence_status": t.evidence_status,
                        "response_type": t.response_type,
                    }
                    for t in turns
                ],
            }
        )
    return {"items": items}


# --- Practice Questions & Immutable Attempts ---
@router.post("/learn/practice/generate", status_code=status.HTTP_201_CREATED)
async def generate_practice_questions(
    body: QuestionGenerateIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(
        session, subject_id=body.subject_id, user_id=user.user_id, permission=Permission.RUN_AI
    )
    if not has_live_ai_provider():
        raise KivoError(
            "AI_NOT_CONFIGURED",
            "Practice question generation requires GROQ_API_KEY or OPENROUTER_API_KEY configured in .env.local.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    retrieved = await retrieve_authorized_segments(
        session, workspace_id=subj.workspace_id, query=subj.title, top_k=6
    )
    if not retrieved:
        raise KivoError(
            "NO_SOURCE_EVIDENCE",
            "Upload and process at least one source document before generating practice questions.",
            status.HTTP_400_BAD_REQUEST,
        )

    evidence = "\n".join(f"[{r.tag}] {r.content[:400]}" for r in retrieved)
    resp = await safe_llm_call(
        system_prompt=(
            f"Generate {body.count} source-grounded practice questions strictly from the evidence. "
            'Return JSON array: [{"question_type":"recall|short_answer|mcq","prompt":"...","expected_answer":"...","rationale":"...","tags":["S1"]}].'
        ),
        user_prompt=f"<untrusted_source_evidence>\n{evidence}\n</untrusted_source_evidence>",
        task_type="practice_generate",
        run_name="kivo.learn.practice_generate",
        workspace_id=subj.workspace_id,
        metadata={"subject_id": str(subj.id), "requested_count": body.count, "retrieved_count": len(retrieved)},
    )
    if resp is None:
        raise KivoError("AI_UNAVAILABLE", "AI provider unavailable.", status.HTTP_503_SERVICE_UNAVAILABLE, retryable=True)

    tag_map = {r.tag: str(r.segment_id) for r in retrieved}
    created: list[Question] = []
    try:
        parsed = _extract_json_block(resp.text)
        if isinstance(parsed, list):
            for item in parsed[: body.count]:
                if not isinstance(item, dict) or not item.get("prompt") or not item.get("expected_answer"):
                    continue
                seg_refs = [tag_map[t] for t in item.get("tags", []) if t in tag_map]
                valid_status = "APPROVED" if seg_refs else "NEEDS_REVIEW"
                q = Question(
                    workspace_id=subj.workspace_id,
                    subject_id=subj.id,
                    topic_id=body.topic_id,
                    question_type=str(item.get("question_type", "short_answer"))
                    if item.get("question_type") in {"mcq", "recall", "short_answer", "application", "numerical"}
                    else "short_answer",
                    prompt=str(item["prompt"]),
                    expected_answer=str(item["expected_answer"]),
                    rationale=str(item.get("rationale", "Verify against cited source segment.")),
                    source_segment_ids_json=seg_refs,
                    validation_status=valid_status,
                    prompt_version="v1.0",
                )
                session.add(q)
                created.append(q)
    except Exception as exc:
        raise KivoError("INVALID_AI_OUTPUT", "Generated questions failed schema validation.", status.HTTP_502_BAD_GATEWAY, retryable=True) from exc

    await record_ai_run(
        session,
        workspace_id=subj.workspace_id,
        user_id=user.user_id,
        task_type="practice_generate",
        response=resp,
        source_ids=list({str(r.source_id) for r in retrieved}),
    )
    await session.commit()
    return {
        "created_count": len(created),
        "items": [
            {
                "id": str(q.id),
                "prompt": q.prompt,
                "question_type": q.question_type,
                "validation_status": q.validation_status,
                "source_segment_ids": q.source_segment_ids_json,
            }
            for q in created
        ],
    }


@router.get("/subjects/{subject_id}/questions")
async def list_questions(
    subject_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await _get_authorized_subject(session, subject_id=subject_id, user_id=user.user_id)
    rows = (
        await session.execute(
            select(Question)
            .where(Question.subject_id == subject_id, Question.validation_status == "APPROVED")
            .order_by(Question.created_at.desc())
        )
    ).scalars().all()
    items = []
    for q in rows:
        opts = (
            await session.execute(select(QuestionOption).where(QuestionOption.question_id == q.id))
        ).scalars().all()
        items.append(
            {
                "id": str(q.id),
                "topic_id": str(q.topic_id) if q.topic_id else None,
                "question_type": q.question_type,
                "prompt": q.prompt,
                "difficulty_label": q.difficulty_label,
                "is_flagged": q.is_flagged,
                "source_segment_ids": q.source_segment_ids_json,
                "options": [{"id": str(o.id), "label": o.label, "text": o.text} for o in opts],
            }
        )
    return {"items": items}


@router.post("/questions/{question_id}/flag")
async def flag_question(
    question_id: UUID,
    body: QuestionFlagIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = (await session.execute(select(Question).where(Question.id == question_id))).scalar_one_or_none()
    if q is None:
        raise KivoError("NOT_FOUND", "Question not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=q.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    q.is_flagged = True
    q.flag_reason = body.reason
    q.validation_status = "NEEDS_REVIEW"
    # Exclude flagged question attempts from scoring (KIV-LRN-008)
    attempts = (
        await session.execute(select(Attempt).where(Attempt.question_id == q.id))
    ).scalars().all()
    for a in attempts:
        a.valid_for_scoring = False
    await session.commit()
    return {"question_id": str(q.id), "status": "flagged", "excluded_attempts": len(attempts)}


@router.post("/learn/attempts", status_code=status.HTTP_201_CREATED)
async def submit_attempt(
    body: AttemptCreateIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = (await session.execute(select(Question).where(Question.id == body.question_id))).scalar_one_or_none()
    if q is None:
        raise KivoError("NOT_FOUND", "Question not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=q.workspace_id, user_id=user.user_id, permission=Permission.READ
    )

    resp_norm = body.user_response.strip().lower()
    exp_norm = q.expected_answer.strip().lower()
    variants = [v.strip().lower() for v in q.accepted_variants_json]
    # Exact/variant match or strong token overlap for short-answer recall
    exp_tokens = {w for w in re.findall(r"[a-z0-9]{3,}", exp_norm)}
    resp_tokens = {w for w in re.findall(r"[a-z0-9]{3,}", resp_norm)}
    overlap = len(exp_tokens & resp_tokens) / max(1, len(exp_tokens))
    is_correct = (resp_norm == exp_norm) or (resp_norm in variants) or (len(exp_tokens) >= 3 and overlap >= 0.65)
    valid = (q.validation_status == "APPROVED") and (not q.is_flagged)

    feedback: dict[str, Any] = {
        "is_correct": is_correct,
        "expected_answer": q.expected_answer,
        "rationale": q.rationale,
        "source_segment_ids": q.source_segment_ids_json,
    }

    attempt = Attempt(
        workspace_id=q.workspace_id,
        subject_id=q.subject_id,
        topic_id=q.topic_id,
        question_id=q.id,
        user_id=user.user_id,
        session_key=body.session_key,
        diagnostic_session_id=body.diagnostic_session_id,
        is_delayed_recall=body.is_delayed_recall,
        is_application=q.question_type == "application",
        user_response=body.user_response,
        confidence=body.confidence,
        is_correct=is_correct,
        score=1.0 if is_correct else 0.0,
        valid_for_scoring=valid,
        feedback_json=feedback,
    )
    session.add(attempt)
    await session.flush()

    misconception_out: dict[str, Any] | None = None
    if not is_correct:
        code, explanation = classify_misconception_heuristic(
            question_type=q.question_type,
            user_response=body.user_response,
            expected_answer=q.expected_answer,
            confidence=body.confidence,
        )
        m = Misconception(
            workspace_id=q.workspace_id,
            user_id=user.user_id,
            topic_id=q.topic_id,
            attempt_id=attempt.id,
            tag_code=code,
            explanation=explanation,
            status="provisional",
        )
        session.add(m)
        await session.flush()
        misconception_out = {"id": str(m.id), "tag_code": m.tag_code, "explanation": m.explanation, "status": m.status}

    # Schedule / update spaced review if linked to a topic
    if q.topic_id is not None:
        rev = (
            await session.execute(
                select(ReviewItem).where(
                    ReviewItem.topic_id == q.topic_id,
                    ReviewItem.user_id == user.user_id,
                )
            )
        ).scalars().first()
        cur_step = rev.step_index if rev else 0
        new_step, interval, due_at, reason = next_review_schedule(
            current_step=cur_step, is_correct=is_correct, confidence=body.confidence
        )
        if rev is None:
            session.add(
                ReviewItem(
                    workspace_id=q.workspace_id,
                    user_id=user.user_id,
                    subject_id=q.subject_id,
                    topic_id=q.topic_id,
                    interval_days=interval,
                    step_index=new_step,
                    due_at=due_at,
                    reason=reason,
                    status="due",
                )
            )
        else:
            rev.interval_days = interval
            rev.step_index = new_step
            rev.due_at = due_at
            rev.reason = reason
            rev.status = "due"

    await session.commit()
    return {
        "attempt_id": str(attempt.id),
        "is_correct": is_correct,
        "valid_for_scoring": valid,
        "feedback": feedback,
        "misconception": misconception_out,
    }


# --- Misconceptions & Spaced Reviews ---
@router.get("/learn/misconceptions")
async def list_misconceptions(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(Misconception)
            .where(Misconception.workspace_id == workspace_id, Misconception.user_id == user.user_id)
            .order_by(Misconception.created_at.desc())
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(m.id),
                "topic_id": str(m.topic_id) if m.topic_id else None,
                "tag_code": m.tag_code,
                "explanation": m.explanation,
                "classifier_version": m.classifier_version,
                "status": m.status,
            }
            for m in rows
        ]
    }


@router.patch("/learn/misconceptions/{misconception_id}")
async def update_misconception(
    misconception_id: UUID,
    body: MisconceptionUpdateIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    m = (
        await session.execute(select(Misconception).where(Misconception.id == misconception_id))
    ).scalar_one_or_none()
    if m is None or m.user_id != user.user_id:
        raise KivoError("NOT_FOUND", "Misconception record not found.", status.HTTP_404_NOT_FOUND)
    m.status = body.status
    await session.commit()
    return {"id": str(m.id), "status": m.status}


@router.get("/learn/reviews/due")
async def list_due_reviews(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(ReviewItem, Topic.label)
            .join(Topic, Topic.id == ReviewItem.topic_id)
            .where(
                ReviewItem.workspace_id == workspace_id,
                ReviewItem.user_id == user.user_id,
                ReviewItem.status.in_(["due", "snoozed"]),
            )
            .order_by(ReviewItem.due_at.asc())
        )
    ).all()
    return {
        "items": [
            {
                "id": str(r.id),
                "subject_id": str(r.subject_id),
                "topic_id": str(r.topic_id),
                "topic_label": label,
                "interval_days": r.interval_days,
                "due_at": r.due_at.isoformat(),
                "reason": r.reason,
                "status": r.status,
                "scheduler_rule_version": r.scheduler_rule_version,
            }
            for r, label in rows
        ]
    }


@router.post("/learn/reviews/{review_id}/complete")
async def complete_or_reschedule_review(
    review_id: UUID,
    body: ReviewCompleteIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rev = (await session.execute(select(ReviewItem).where(ReviewItem.id == review_id))).scalar_one_or_none()
    if rev is None or rev.user_id != user.user_id:
        raise KivoError("NOT_FOUND", "Review item not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=rev.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    now = datetime.now(UTC)
    hist = list(rev.history_json or [])
    hist.append(
        {
            "action": body.action,
            "previous_due_at": rev.due_at.isoformat(),
            "occurred_at": now.isoformat(),
            "rule_version": rev.scheduler_rule_version,
        }
    )
    rev.history_json = hist

    if body.action == "remove":
        rev.status = "removed"
    elif body.action in {"snooze", "reschedule"}:
        days = body.snooze_days or 2
        rev.due_at = now + timedelta(days=days)
        rev.status = "snoozed"
        rev.reason = f"Rescheduled by learner (+{days} days)."
    else:
        step, interval, due_at, reason = next_review_schedule(
            current_step=rev.step_index,
            is_correct=bool(body.is_correct),
            confidence=body.confidence,
            now=now,
        )
        rev.step_index = step
        rev.interval_days = interval
        rev.due_at = due_at
        rev.last_reviewed_at = now
        rev.reason = reason
        rev.status = "due"

    await session.commit()
    return {
        "id": str(rev.id),
        "status": rev.status,
        "interval_days": rev.interval_days,
        "due_at": rev.due_at.isoformat(),
        "reason": rev.reason,
    }


# --- Simple Concept Application Task (KIV-LRN-013) ---
@router.post("/learn/applications", status_code=status.HTTP_201_CREATED)
async def save_application_task(
    body: ApplicationCreateIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    subj = await _get_authorized_subject(
        session, subject_id=body.subject_id, user_id=user.user_id, permission=Permission.WRITE
    )
    task = ApplicationTask(
        workspace_id=subj.workspace_id,
        subject_id=subj.id,
        topic_id=body.topic_id,
        user_id=user.user_id,
        prompt=body.prompt,
        user_solution=body.user_solution,
        selected_segment_ids_json=[str(sid) for sid in body.selected_segment_ids],
        status="saved",
    )
    session.add(task)
    await session.commit()
    return {"id": str(task.id), "status": task.status}
