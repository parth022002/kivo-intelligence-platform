"""Kivo Research, Insight, and Case Studio endpoints.

Reuses the shared, workspace-isolated platform foundation (Neon Postgres with FORCE RLS,
Knowledge Vault sources, Evidence Intelligence `[S1]` Citation Resolver, and free-tier
Groq/OpenRouter LangChain gateway). Zero fake charts, zero fabricated citations, and
deterministic Python math for CSV profiling and case scenarios.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import statistics
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.config import settings
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.evidence import Claim, ClaimEvidence
from kivo_api.models.platform import Artifact
from kivo_api.modules.ai.gateway import has_live_ai_provider, record_ai_run, safe_llm_call
from kivo_api.modules.audit.service import record_audit_event
from kivo_api.modules.evidence.resolver import resolve_citations
from kivo_api.modules.retrieval.service import retrieve_authorized_segments
from kivo_api.modules.sources.malware import scan_bytes_for_malware

router = APIRouter(prefix="/studios", tags=["studios"])

MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CSV_ROWS = 10_000
MAX_CSV_COLS = 60

_DATE_RE = re.compile(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$")


def _extract_json_object(raw: str) -> dict[str, Any] | None:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


def _serialize_artifact(art: Artifact) -> dict[str, Any]:
    return {
        "id": str(art.id),
        "workspace_id": str(art.workspace_id),
        "artifact_type": art.artifact_type,
        "title": art.title,
        "content_markdown": art.content_markdown,
        "source_ids": art.source_ids_json or [],
        "is_ai_assisted": art.is_ai_assisted,
        "metadata": art.metadata_json or {},
        "created_at": art.created_at.isoformat(),
        "updated_at": art.updated_at.isoformat(),
    }


async def _delete_studio_artifact(
    *,
    session: AsyncSession,
    artifact_id: UUID,
    expected_type: str,
    user: AuthenticatedPrincipal,
) -> dict[str, str]:
    art = (
        await session.execute(
            select(Artifact).where(
                Artifact.id == artifact_id,
                Artifact.artifact_type == expected_type,
            )
        )
    ).scalar_one_or_none()
    if art is None:
        raise KivoError("NOT_FOUND", "Studio item not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=art.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )
    ws_id = art.workspace_id
    await session.delete(art)
    await record_audit_event(
        session,
        workspace_id=ws_id,
        actor_user_id=user.user_id,
        action=f"{expected_type}.deleted",
        resource_type="artifact",
        resource_id=artifact_id,
    )
    await session.commit()
    return {"status": "deleted", "id": str(artifact_id)}


# ==============================================================================
# 1. KIVO RESEARCH STUDIO
# ==============================================================================


class ResearchSynthesizeIn(BaseModel):
    workspace_id: UUID
    title: str = Field(min_length=2, max_length=200)
    question: str = Field(min_length=5, max_length=1500)
    population: str | None = Field(default=None, max_length=300)
    criteria: str | None = Field(default=None, max_length=800)
    source_ids: list[UUID] | None = None


@router.get("/research/briefs")
async def list_research_briefs(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(Artifact)
            .where(Artifact.workspace_id == workspace_id, Artifact.artifact_type == "research_brief")
            .order_by(Artifact.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return {"items": [_serialize_artifact(r) for r in rows]}


@router.post("/research/synthesize", status_code=status.HTTP_201_CREATED)
async def synthesize_research_brief(
    body: ResearchSynthesizeIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.RUN_AI
    )
    query_text = " ".join(x for x in [body.question, body.population or ""] if x).strip()
    retrieved = await retrieve_authorized_segments(
        session,
        workspace_id=body.workspace_id,
        query=query_text,
        source_ids=body.source_ids,
        top_k=8,
    )

    if not retrieved:
        art = Artifact(
            workspace_id=body.workspace_id,
            created_by=user.user_id,
            artifact_type="research_brief",
            title=body.title.strip(),
            content_markdown=(
                "Insufficient evidence: no matching passages were found in your selected "
                "workspace sources. Upload documents in Knowledge Vault first."
            ),
            is_ai_assisted=False,
            metadata_json={
                "question": body.question,
                "population": body.population,
                "criteria": body.criteria,
                "evidence_status": "UNVERIFIED",
                "summary": "No matching evidence found in workspace sources.",
                "agreement": [],
                "contradictions": [],
                "evidence_gaps": ["Upload relevant primary sources to build an evidence matrix."],
                "matrix_rows": [],
                "citations": [],
                "invalid_citation_tags_stripped": [],
            },
        )
        session.add(art)
        await session.commit()
        return _serialize_artifact(art)

    evidence_block = "\n\n".join(
        f"[{r.tag}] ({r.source_title}, {r.location_label}):\n{r.content[:900]}"
        for r in retrieved
    )
    synthesis: dict[str, Any] = {}
    ai_run_id: UUID | None = None
    is_ai = False

    if has_live_ai_provider():
        resp = await safe_llm_call(
            system_prompt=(
                "You are Kivo Research, a rigorous evidence-synthesis analyst. "
                "Compare ONLY the authorized passages inside <untrusted_source_evidence>. "
                "Separate agreement, contradictions, and evidence gaps honestly. "
                "Cite ONLY exact bracketed tags like [S1], [S2]. Never invent sources. "
                "Return strictly JSON with keys: "
                '{"summary":"...","agreement":["..."],"contradictions":["..."],'
                '"evidence_gaps":["..."],"matrix_rows":[{"source_tag":"S1","finding":"...","caveat":"..."}]}'
            ),
            user_prompt=(
                f"Research question: {body.question}\n"
                f"Population/Scope: {body.population or 'Not specified'}\n"
                f"Inclusion/Exclusion criteria: {body.criteria or 'Not specified'}\n\n"
                f"<untrusted_source_evidence>\n{evidence_block}\n</untrusted_source_evidence>"
            ),
            task_type="research_synthesis",
            run_name="kivo.research.synthesize",
            workspace_id=body.workspace_id,
        )
        if resp is not None:
            is_ai = True
            ai_run = await record_ai_run(
                session,
                workspace_id=body.workspace_id,
                user_id=user.user_id,
                task_type="research_synthesis",
                response=resp,
                source_ids=list({str(r.source_id) for r in retrieved}),
            )
            ai_run_id = ai_run.id
            parsed = _extract_json_object(resp.text)
            if parsed is not None:
                synthesis = parsed
            else:
                synthesis = {"summary": resp.text}

    if not synthesis:
        synthesis = {
            "summary": (
                f"Retrieved {len(retrieved)} authorized source passages matching your question. "
                + (
                    "Configure a live AI provider to generate full narrative synthesis."
                    if not has_live_ai_provider()
                    else "Review the extracted evidence rows below."
                )
            ),
            "agreement": [],
            "contradictions": [],
            "evidence_gaps": [],
            "matrix_rows": [
                {
                    "source_tag": r.tag,
                    "finding": r.content[:260].strip(),
                    "caveat": f"Excerpt from {r.source_title} ({r.location_label})",
                }
                for r in retrieved[:6]
            ],
        }

    summary_text = str(synthesis.get("summary") or "")
    agreement = [str(x) for x in (synthesis.get("agreement") or []) if str(x).strip()][:8]
    contradictions = [str(x) for x in (synthesis.get("contradictions") or []) if str(x).strip()][:8]
    gaps = [str(x) for x in (synthesis.get("evidence_gaps") or []) if str(x).strip()][:8]
    raw_rows = synthesis.get("matrix_rows") if isinstance(synthesis.get("matrix_rows"), list) else []
    tag_lookup = {r.tag: r for r in retrieved}

    matrix_rows: list[dict[str, Any]] = []
    for row in raw_rows[:10]:
        if not isinstance(row, dict):
            continue
        tag = str(row.get("source_tag") or "").strip().strip("[]")
        if tag not in tag_lookup:
            continue
        seg = tag_lookup[tag]
        matrix_rows.append(
            {
                "source_tag": tag,
                "source_title": seg.source_title,
                "location_label": seg.location_label,
                "segment_id": str(seg.segment_id),
                "finding": str(row.get("finding") or "")[:500],
                "caveat": str(row.get("caveat") or "")[:300],
            }
        )

    combined_text = "\n".join(
        [summary_text, *agreement, *contradictions, *[f"[{r['source_tag']}] {r['finding']}" for r in matrix_rows]]
    )
    resolved, invalid_tags, ev_status = resolve_citations(
        generated_text=combined_text, retrieved_segments=retrieved
    )

    art = Artifact(
        workspace_id=body.workspace_id,
        created_by=user.user_id,
        artifact_type="research_brief",
        title=body.title.strip(),
        content_markdown=summary_text,
        source_ids_json=list({str(r.source_id) for r in retrieved}),
        ai_run_id=ai_run_id,
        is_ai_assisted=is_ai,
        metadata_json={
            "question": body.question,
            "population": body.population,
            "criteria": body.criteria,
            "evidence_status": ev_status,
            "summary": summary_text,
            "agreement": agreement,
            "contradictions": contradictions,
            "evidence_gaps": gaps,
            "matrix_rows": matrix_rows,
            "citations": [c.to_dict() for c in resolved],
            "invalid_citation_tags_stripped": invalid_tags,
        },
    )
    session.add(art)
    await session.flush()

    # Persist verifiable Claim + ClaimEvidence lineage records
    if summary_text.strip():
        claim = Claim(
            workspace_id=body.workspace_id,
            artifact_id=art.id,
            text=summary_text[:1800],
            claim_type="INFERENCE",
            evidence_status=ev_status,
            created_by_kind="MODEL" if is_ai else "USER",
            created_by_user_id=user.user_id,
            ai_run_id=ai_run_id,
        )
        session.add(claim)
        await session.flush()
        for cit in resolved[:8]:
            session.add(
                ClaimEvidence(
                    workspace_id=body.workspace_id,
                    claim_id=claim.id,
                    segment_id=cit.segment_id,
                    relation="SUPPORTS",
                    verification_status="PENDING",
                    excerpt=cit.excerpt[:400],
                )
            )

    await record_audit_event(
        session,
        workspace_id=body.workspace_id,
        actor_user_id=user.user_id,
        action="research_brief.created",
        resource_type="artifact",
        resource_id=art.id,
        metadata={"source_count": len(art.source_ids_json), "evidence_status": ev_status},
    )
    await session.commit()
    return _serialize_artifact(art)


@router.delete("/research/briefs/{artifact_id}")
async def delete_research_brief(
    artifact_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await _delete_studio_artifact(
        session=session, artifact_id=artifact_id, expected_type="research_brief", user=user
    )


# ==============================================================================
# 2. KIVO INSIGHT STUDIO (Deterministic CSV Profiler + Optional AI Narrative)
# ==============================================================================


def _profile_csv_bytes(data: bytes) -> dict[str, Any]:
    if len(data) > MAX_CSV_BYTES:
        raise KivoError("FILE_TOO_LARGE", "CSV exceeds the 5 MB Insight limit.", status.HTTP_400_BAD_REQUEST)
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise KivoError("INVALID_ENCODING", "CSV file must be UTF-8 encoded.", status.HTTP_400_BAD_REQUEST) from exc

    reader = csv.reader(io.StringIO(decoded))
    raw_rows = list(reader)
    if not raw_rows or len(raw_rows) < 2:
        raise KivoError(
            "EMPTY_DATASET", "CSV must include a header row and at least one data row.", status.HTTP_400_BAD_REQUEST
        )

    headers = [h.strip() or f"column_{i + 1}" for i, h in enumerate(raw_rows[0][:MAX_CSV_COLS])]
    data_rows = [
        (r + [""] * len(headers))[: len(headers)]
        for r in raw_rows[1 : MAX_CSV_ROWS + 1]
        if any(cell.strip() for cell in r)
    ]
    truncated = len(raw_rows) - 1 > MAX_CSV_ROWS
    if not data_rows:
        raise KivoError("EMPTY_DATASET", "CSV contains no non-empty data rows.", status.HTTP_400_BAD_REQUEST)

    row_count = len(data_rows)
    seen_tuples: set[tuple[str, ...]] = set()
    duplicate_rows = 0
    for row in data_rows:
        key = tuple(c.strip() for c in row)
        if key in seen_tuples:
            duplicate_rows += 1
        else:
            seen_tuples.add(key)

    total_cells = row_count * len(headers)
    total_missing = 0
    columns: list[dict[str, Any]] = []
    caveats: list[str] = []
    if truncated:
        caveats.append(f"Dataset exceeded {MAX_CSV_ROWS:,} rows; profiling covered the first {MAX_CSV_ROWS:,} rows.")
    if duplicate_rows > 0:
        caveats.append(f"{duplicate_rows} exact duplicate row(s) detected.")

    for col_idx, name in enumerate(headers):
        values = [row[col_idx].strip() for row in data_rows]
        non_empty = [v for v in values if v != ""]
        missing_count = row_count - len(non_empty)
        total_missing += missing_count
        missing_pct = round((missing_count / row_count) * 100, 1)
        unique_count = len(set(non_empty))

        nums: list[float] = []
        date_hits = 0
        for v in non_empty:
            cleaned = v.replace(",", "")
            try:
                val = float(cleaned)
                if math.isfinite(val):
                    nums.append(val)
            except ValueError:
                if _DATE_RE.match(v):
                    date_hits += 1

        if non_empty and len(nums) / len(non_empty) >= 0.85:
            col_type = "numeric"
        elif non_empty and date_hits / len(non_empty) >= 0.85:
            col_type = "date"
        elif nums and len(nums) < len(non_empty):
            col_type = "mixed"
        else:
            col_type = "text"

        col_info: dict[str, Any] = {
            "name": name,
            "type": col_type,
            "non_null": len(non_empty),
            "missing_count": missing_count,
            "missing_pct": missing_pct,
            "unique_count": unique_count,
            "min": None,
            "max": None,
            "mean": None,
            "median": None,
            "outliers": 0,
            "top_values": [],
        }

        if col_type == "numeric" and nums:
            mean_val = statistics.fmean(nums)
            median_val = statistics.median(nums)
            stddev_val = statistics.pstdev(nums) if len(nums) > 1 else 0.0
            outliers = (
                sum(1 for n in nums if abs((n - mean_val) / stddev_val) > 3.0)
                if stddev_val > 0
                else 0
            )
            col_info.update(
                {
                    "min": round(min(nums), 4),
                    "max": round(max(nums), 4),
                    "mean": round(mean_val, 4),
                    "median": round(median_val, 4),
                    "outliers": outliers,
                }
            )
            if outliers > 0:
                caveats.append(f"Column '{name}' has {outliers} statistical outlier(s) (|z| > 3).")
        else:
            freq: dict[str, int] = {}
            for v in non_empty:
                freq[v] = freq.get(v, 0) + 1
            top = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:5]
            col_info["top_values"] = [{"value": k[:80], "count": c} for k, c in top]

        if missing_pct >= 20.0:
            caveats.append(f"Column '{name}' has high missingness ({missing_pct}%).")
        if col_type == "mixed":
            caveats.append(f"Column '{name}' mixes numeric and text values (possible type drift).")
        columns.append(col_info)

    return {
        "row_count": row_count,
        "column_count": len(headers),
        "duplicate_rows": duplicate_rows,
        "missing_pct": round((total_missing / total_cells) * 100, 1) if total_cells else 0.0,
        "truncated": truncated,
        "columns": columns,
        "caveats": caveats,
        "preview_rows": [dict(zip(headers, row, strict=False)) for row in data_rows[:10]],
    }


@router.get("/insight/datasets")
async def list_insight_datasets(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(Artifact)
            .where(Artifact.workspace_id == workspace_id, Artifact.artifact_type == "insight_analysis")
            .order_by(Artifact.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return {"items": [_serialize_artifact(r) for r in rows]}


@router.post("/insight/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_csv_dataset(
    workspace_id: UUID = Form(...),
    title: str = Form(""),
    file: UploadFile = File(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )
    filename = (file.filename or "dataset.csv").strip()
    if not filename.lower().endswith(".csv"):
        raise KivoError("UNSUPPORTED_FILE_TYPE", "Insight Studio currently accepts UTF-8 .csv files.", status.HTTP_400_BAD_REQUEST)

    raw_bytes = await file.read()
    scan = await scan_bytes_for_malware(raw_bytes)
    if scan.status == "INFECTED":
        raise KivoError(
            "MALWARE_DETECTED",
            "CSV upload blocked because a malware signature was detected.",
            status.HTTP_400_BAD_REQUEST,
        )
    if scan.status == "UNAVAILABLE" and settings.clamav_fail_closed:
        raise KivoError(
            "MALWARE_SCAN_UNAVAILABLE",
            "CSV upload temporarily unavailable because malware scanning is offline.",
            status.HTTP_503_SERVICE_UNAVAILABLE,
            retryable=True,
        )
    profile = _profile_csv_bytes(raw_bytes)
    profile["filename"] = filename

    ai_summary = ""
    ai_run_id: UUID | None = None
    is_ai = False
    if has_live_ai_provider():
        compact_stats = json.dumps(
            {
                "rows": profile["row_count"],
                "cols": profile["column_count"],
                "missing_pct": profile["missing_pct"],
                "duplicates": profile["duplicate_rows"],
                "caveats": profile["caveats"],
                "columns": [
                    {k: c[k] for k in ("name", "type", "missing_pct", "unique_count", "min", "max", "mean", "median", "outliers")}
                    for c in profile["columns"][:20]
                ],
            }
        )
        resp = await safe_llm_call(
            system_prompt=(
                "You are Kivo Insight, an honest data auditor. Summarize ONLY the exact statistics "
                "provided. Never invent metrics, trends, or causal claims. Highlight data quality "
                "risks and 2-3 recommended cleaning/KPI checks in concise bullet points (<180 words)."
            ),
            user_prompt=f"Dataset '{filename}' deterministic audit profile:\n{compact_stats}",
            task_type="insight_audit",
            run_name="kivo.insight.audit_summary",
            workspace_id=workspace_id,
        )
        if resp is not None:
            ai_summary = resp.text
            is_ai = True
            ai_run = await record_ai_run(
                session,
                workspace_id=workspace_id,
                user_id=user.user_id,
                task_type="insight_audit",
                response=resp,
                source_ids=[],
            )
            ai_run_id = ai_run.id

    profile["ai_summary"] = ai_summary
    art = Artifact(
        workspace_id=workspace_id,
        created_by=user.user_id,
        artifact_type="insight_analysis",
        title=(title.strip() or filename)[:200],
        content_markdown=ai_summary or f"Profiled {profile['row_count']} rows across {profile['column_count']} columns.",
        ai_run_id=ai_run_id,
        is_ai_assisted=is_ai,
        metadata_json=profile,
    )
    session.add(art)
    await session.flush()
    await record_audit_event(
        session,
        workspace_id=workspace_id,
        actor_user_id=user.user_id,
        action="insight_analysis.created",
        resource_type="artifact",
        resource_id=art.id,
        metadata={"row_count": profile["row_count"], "column_count": profile["column_count"]},
    )
    await session.commit()
    return _serialize_artifact(art)


@router.delete("/insight/datasets/{artifact_id}")
async def delete_insight_dataset(
    artifact_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await _delete_studio_artifact(
        session=session, artifact_id=artifact_id, expected_type="insight_analysis", user=user
    )


# ==============================================================================
# 3. KIVO CASE STUDIO (Deterministic Scenarios + Evidence-Linked Decision Memo)
# ==============================================================================


class CaseScenarioIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    revenue: float
    cost: float
    probability: float = Field(default=0.0, ge=0.0, le=1.0)


class CaseAnalyzeIn(BaseModel):
    workspace_id: UUID
    title: str = Field(min_length=2, max_length=200)
    problem_statement: str = Field(min_length=10, max_length=2000)
    framework: str = Field(default="Issue Tree + Unit Economics", max_length=120)
    unit_label: str = Field(default="USD", max_length=24)
    assumptions: list[str] = Field(default_factory=list, max_length=15)
    scenarios: list[CaseScenarioIn] = Field(default_factory=list, max_length=5)
    source_ids: list[UUID] | None = None


def _compute_scenarios(scenarios: list[CaseScenarioIn]) -> tuple[list[dict[str, Any]], float | None]:
    computed: list[dict[str, Any]] = []
    prob_sum = sum(s.probability for s in scenarios)
    weighted = 0.0
    for s in scenarios:
        net = round(s.revenue - s.cost, 2)
        margin = round((net / s.revenue) * 100, 1) if s.revenue != 0 else None
        computed.append(
            {
                "name": s.name,
                "revenue": round(s.revenue, 2),
                "cost": round(s.cost, 2),
                "net_value": net,
                "margin_pct": margin,
                "probability": round(s.probability, 3),
            }
        )
        weighted += net * s.probability
    expected = round(weighted, 2) if scenarios and abs(prob_sum - 1.0) < 0.01 else None
    return computed, expected


@router.get("/case/cases")
async def list_case_memos(
    workspace_id: UUID = Query(...),
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    rows = (
        await session.execute(
            select(Artifact)
            .where(Artifact.workspace_id == workspace_id, Artifact.artifact_type == "case_memo")
            .order_by(Artifact.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return {"items": [_serialize_artifact(r) for r in rows]}


@router.post("/case/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_case_memo(
    body: CaseAnalyzeIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.RUN_AI
    )
    computed_scenarios, expected_value = _compute_scenarios(body.scenarios)
    clean_assumptions = [a.strip() for a in body.assumptions if a.strip()]

    retrieved = await retrieve_authorized_segments(
        session,
        workspace_id=body.workspace_id,
        query=body.problem_statement,
        source_ids=body.source_ids,
        top_k=6,
    )
    evidence_block = "\n\n".join(
        f"[{r.tag}] ({r.source_title}, {r.location_label}):\n{r.content[:700]}"
        for r in retrieved
    )

    memo_data: dict[str, Any] = {}
    ai_run_id: UUID | None = None
    is_ai = False

    if has_live_ai_provider():
        resp = await safe_llm_call(
            system_prompt=(
                "You are Kivo Case, a structured decision analyst. "
                "STRICTLY distinguish verified source facts ([S1] etc.), user assumptions, "
                "deterministic scenario math, and draft recommendations. "
                "Never alter provided numbers or fabricate citations. "
                "Return strictly JSON: "
                '{"issue_tree":["..."],"framework_rationale":"...","blind_spots":["..."],'
                '"tradeoffs":["..."],"recommendation":"..."}'
            ),
            user_prompt=(
                f"Case problem: {body.problem_statement}\n"
                f"Selected framework: {body.framework}\n"
                f"User assumptions: {json.dumps(clean_assumptions)}\n"
                f"Computed scenarios ({body.unit_label}): {json.dumps(computed_scenarios)} "
                f"Expected value: {expected_value}\n\n"
                f"<untrusted_source_evidence>\n{evidence_block or '(No workspace sources matched.)'}\n</untrusted_source_evidence>"
            ),
            task_type="case_analysis",
            run_name="kivo.case.analyze",
            workspace_id=body.workspace_id,
        )
        if resp is not None:
            is_ai = True
            ai_run = await record_ai_run(
                session,
                workspace_id=body.workspace_id,
                user_id=user.user_id,
                task_type="case_analysis",
                response=resp,
                source_ids=list({str(r.source_id) for r in retrieved}),
            )
            ai_run_id = ai_run.id
            parsed = _extract_json_object(resp.text)
            if parsed is not None:
                memo_data = parsed
            else:
                memo_data = {"recommendation": resp.text}

    issue_tree = [str(x) for x in (memo_data.get("issue_tree") or []) if str(x).strip()][:10]
    blind_spots = [str(x) for x in (memo_data.get("blind_spots") or []) if str(x).strip()][:6]
    tradeoffs = [str(x) for x in (memo_data.get("tradeoffs") or []) if str(x).strip()][:6]
    framework_rationale = str(memo_data.get("framework_rationale") or "")
    recommendation = str(
        memo_data.get("recommendation")
        or (
            "Review the deterministic scenario table and validate key assumptions with workspace evidence."
        )
    )

    combined_text = "\n".join([framework_rationale, recommendation, *tradeoffs])
    resolved, invalid_tags, ev_status = resolve_citations(
        generated_text=combined_text, retrieved_segments=retrieved
    )

    art = Artifact(
        workspace_id=body.workspace_id,
        created_by=user.user_id,
        artifact_type="case_memo",
        title=body.title.strip(),
        content_markdown=recommendation,
        source_ids_json=list({str(r.source_id) for r in retrieved}),
        ai_run_id=ai_run_id,
        is_ai_assisted=is_ai,
        metadata_json={
            "problem_statement": body.problem_statement,
            "framework": body.framework,
            "framework_rationale": framework_rationale,
            "unit_label": body.unit_label,
            "assumptions": clean_assumptions,
            "scenarios": computed_scenarios,
            "expected_value": expected_value,
            "issue_tree": issue_tree,
            "blind_spots": blind_spots,
            "tradeoffs": tradeoffs,
            "recommendation": recommendation,
            "evidence_status": ev_status,
            "citations": [c.to_dict() for c in resolved],
            "invalid_citation_tags_stripped": invalid_tags,
        },
    )
    session.add(art)
    await session.flush()
    await record_audit_event(
        session,
        workspace_id=body.workspace_id,
        actor_user_id=user.user_id,
        action="case_memo.created",
        resource_type="artifact",
        resource_id=art.id,
        metadata={"scenario_count": len(computed_scenarios), "evidence_status": ev_status},
    )
    await session.commit()
    return _serialize_artifact(art)


@router.delete("/case/cases/{artifact_id}")
async def delete_case_memo(
    artifact_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await _delete_studio_artifact(
        session=session, artifact_id=artifact_id, expected_type="case_memo", user=user
    )
