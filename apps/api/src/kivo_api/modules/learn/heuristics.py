"""Deterministic v1 learning heuristics from KIVO PDRD v1.0 (§8.3, §8.4, §8.5, §8.7).

Every formula is pure, deterministic, versioned, and unit-testable.
Models NEVER override mastery gating or review interval rules.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

PLANNER_RULE_VERSION = "v1.0"
MASTERY_RULE_VERSION = "v1.0"
SCHEDULER_RULE_VERSION = "v1.0"
CLASSIFIER_VERSION = "v1.0"

MIN_VALID_ATTEMPTS = 5
MIN_SESSIONS = 2
RECENCY_HALF_LIFE_DAYS = 30.0
DEFAULT_REVIEW_INTERVALS_DAYS = [1, 3, 7, 14, 30]


@dataclass(frozen=True)
class PriorityResult:
    score: float
    components: dict[str, float | None]
    normalized_weights: dict[str, float]
    rationale: str
    rule_version: str = PLANNER_RULE_VERSION


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def compute_priority_score(
    *,
    mastery_estimate: float | None = None,
    due_review_urgency: float | None = None,
    syllabus_importance: float | None = None,
    deadline_urgency: float | None = None,
    learner_interest: float | None = None,
) -> PriorityResult:
    """Compute PDRD §8.3 priority score with transparent weight renormalization."""
    raw_weights = {
        "learning_gap": (0.40, None if mastery_estimate is None else _clamp01(1.0 - mastery_estimate)),
        "due_review_urgency": (0.25, None if due_review_urgency is None else _clamp01(due_review_urgency)),
        "syllabus_importance": (0.20, None if syllabus_importance is None else _clamp01(syllabus_importance)),
        "deadline_urgency": (0.10, None if deadline_urgency is None else _clamp01(deadline_urgency)),
        "learner_interest": (0.05, None if learner_interest is None else _clamp01(learner_interest)),
    }

    available = {k: (w, v) for k, (w, v) in raw_weights.items() if v is not None}
    components = {k: (None if v is None else round(v, 4)) for k, (_, v) in raw_weights.items()}

    if not available:
        return PriorityResult(
            score=0.5,
            components=components,
            normalized_weights={},
            rationale="Default starting priority — add diagnostic or syllabus signals to personalize.",
        )

    total_w = sum(w for w, _ in available.values())
    norm_weights = {k: round(w / total_w, 4) for k, (w, _) in available.items()}
    score = sum((w / total_w) * v for w, v in available.values() if v is not None)

    missing = [k for k, (_, v) in raw_weights.items() if v is None]
    parts = [f"{k.replace('_', ' ')}: {components[k]:.0%}" for k in available]
    rationale = "Based on " + ", ".join(parts)
    if missing:
        rationale += f" (weights renormalized; missing: {', '.join(m.replace('_', ' ') for m in missing)})"

    return PriorityResult(
        score=round(_clamp01(score), 4),
        components=components,
        normalized_weights=norm_weights,
        rationale=rationale,
    )


@dataclass(frozen=True)
class AttemptSignal:
    is_correct: bool
    session_key: str
    occurred_at: datetime
    is_delayed_recall: bool = False
    is_application: bool = False
    confidence: str = "medium"
    valid_for_scoring: bool = True


@dataclass(frozen=True)
class MasteryResult:
    status: str  # not_enough_evidence | provisional | developing | supported_by_repeated_evidence
    estimate: float | None
    attempt_count: int
    session_count: int
    components: dict[str, float | None]
    confidence_note: str | None
    rule_version: str = MASTERY_RULE_VERSION


def compute_mastery_estimate(
    attempts: list[AttemptSignal], *, now: datetime | None = None
) -> MasteryResult:
    """Compute PDRD §8.4 mastery estimate with strict minimum-evidence gating."""
    ref_time = now or datetime.now(UTC)
    valid = [a for a in attempts if a.valid_for_scoring]
    attempt_count = len(valid)
    session_count = len({a.session_key for a in valid})

    if attempt_count < MIN_VALID_ATTEMPTS or session_count < MIN_SESSIONS:
        return MasteryResult(
            status="not_enough_evidence",
            estimate=None,
            attempt_count=attempt_count,
            session_count=session_count,
            components={"recent_accuracy": None, "delayed_recall": None, "application": None},
            confidence_note=(
                f"Need at least {MIN_VALID_ATTEMPTS} valid attempts across {MIN_SESSIONS} sessions "
                f"(currently {attempt_count} attempts across {session_count} session(s))."
            ),
        )

    # Recency-weighted accuracy (half-life = 30 days)
    weighted_sum = 0.0
    weight_total = 0.0
    for a in valid:
        occ = a.occurred_at if a.occurred_at.tzinfo else a.occurred_at.replace(tzinfo=UTC)
        age_days = max(0.0, (ref_time - occ).total_seconds() / 86400.0)
        w = math.exp(-math.log(2.0) * age_days / RECENCY_HALF_LIFE_DAYS)
        weighted_sum += w * (1.0 if a.is_correct else 0.0)
        weight_total += w
    recent_acc = weighted_sum / weight_total if weight_total > 0 else 0.0

    delayed = [a for a in valid if a.is_delayed_recall]
    delayed_acc = (
        sum(1.0 for a in delayed if a.is_correct) / len(delayed) if delayed else None
    )
    apps = [a for a in valid if a.is_application]
    app_acc = sum(1.0 for a in apps if a.is_correct) / len(apps) if apps else None

    comp_weights = [
        (0.40, recent_acc),
        (0.35, delayed_acc),
        (0.25, app_acc),
    ]
    avail = [(w, v) for w, v in comp_weights if v is not None]
    total_w = sum(w for w, _ in avail)
    estimate = round(_clamp01(sum((w / total_w) * v for w, v in avail)), 4)

    if attempt_count >= 10 and delayed_acc is not None and estimate >= 0.75:
        status = "supported_by_repeated_evidence"
    elif attempt_count >= 7:
        status = "developing"
    else:
        status = "provisional"

    high_conf_misses = sum(1 for a in valid if a.confidence == "high" and not a.is_correct)
    conf_note = (
        f"Calibration note: {high_conf_misses} high-confidence miss(es) recorded — review those carefully."
        if high_conf_misses > 0
        else None
    )

    return MasteryResult(
        status=status,
        estimate=estimate,
        attempt_count=attempt_count,
        session_count=session_count,
        components={
            "recent_accuracy": round(recent_acc, 4),
            "delayed_recall": None if delayed_acc is None else round(delayed_acc, 4),
            "application": None if app_acc is None else round(app_acc, 4),
        },
        confidence_note=conf_note,
    )


def next_review_schedule(
    *,
    current_step: int,
    is_correct: bool,
    confidence: str,
    now: datetime | None = None,
) -> tuple[int, int, datetime, str]:
    """Deterministic UTC spaced-review scheduler (PDRD §8.7).

    Returns: `(new_step_index, interval_days, next_due_at_utc, reason)`
    """
    ref = now or datetime.now(UTC)
    if not is_correct:
        new_step = 0
        interval = 1
        reason = "Incorrect response — scheduled for next-day recovery review."
    elif confidence == "low":
        new_step = max(0, current_step)
        interval = 1
        reason = "Correct with low confidence — reinforcing tomorrow."
    elif confidence == "medium":
        new_step = min(len(DEFAULT_REVIEW_INTERVALS_DAYS) - 1, current_step + 1)
        interval = max(3, DEFAULT_REVIEW_INTERVALS_DAYS[new_step])
        reason = "Correct with medium confidence — spaced interval increased."
    else:
        new_step = min(len(DEFAULT_REVIEW_INTERVALS_DAYS) - 1, current_step + 1)
        interval = DEFAULT_REVIEW_INTERVALS_DAYS[new_step]
        reason = f"Correct with high confidence — next review in {interval} days."
    return new_step, interval, ref + timedelta(days=interval), reason


def classify_misconception_heuristic(
    *, question_type: str, user_response: str, expected_answer: str, confidence: str
) -> tuple[str, str]:
    """Deterministic initial misconception candidate from controlled 7-code taxonomy."""
    resp_clean = user_response.strip().lower()
    exp_clean = expected_answer.strip().lower()

    if not resp_clean:
        return (
            "QUESTION_MISREAD",
            "No substantive response provided; verify what the question is asking.",
        )
    if question_type == "numerical":
        return (
            "CALCULATION_ERROR",
            "Response differs from expected numerical result; check formula, units, and arithmetic.",
        )
    if question_type == "application":
        return (
            "TRANSFER_GAP",
            "Applying this concept in a new scenario needs review — revisit a worked example.",
        )
    if confidence == "low" and len(resp_clean) < max(10, len(exp_clean) // 4):
        return (
            "CONCEPT_GAP",
            "Core concept appears unclear — review the cited source explanation first.",
        )
    if len(set(resp_clean.split()) & set(exp_clean.split())) >= max(1, len(exp_clean.split()) // 3):
        return (
            "CARELESS_EXECUTION",
            "Close to expected answer — double-check specific wording or constraints.",
        )
    return (
        "CONCEPT_GAP",
        "Answer diverged from source-supported explanation; compare against cited evidence.",
    )
