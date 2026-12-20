"""Typed, workspace-scoped, read-only tool registry for KIVO Agentic RAG.

Security guarantees:
- Zero arbitrary code execution (`safe_calculate` uses Python `ast` whitelist only).
- Every DB tool enforces `workspace_id` and non-deleted status at query time.
- Tools never mutate user data, exfiltrate secrets, or cross workspace boundaries.
"""

from __future__ import annotations

import ast
import math
import operator
import re
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.models.evidence import Claim
from kivo_api.models.sources import Source
from kivo_api.modules.retrieval.service import RetrievedSegment, retrieve_multi_query_rrf

_ALLOWED_BIN_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_ALLOWED_FUNCS: dict[str, Any] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "log": math.log,
    "pow": pow,
}
_MAX_EXPONENT = 100
_MATH_EXPR_RE = re.compile(
    r"(?:calculate|compute|evaluate|solve|what is|=)\s*((?:(?:sqrt|log|min|max|abs|round|pow)\s*)?[0-9+\-*/().^%,\s]{3,80})",
    re.IGNORECASE,
)
_THOUSANDS_COMMA_RE = re.compile(r"(?<=\d),(?=\d{3}\b)")


@dataclass(frozen=True)
class ToolExecutionRecord:
    tool: str
    summary: str
    result_count: int
    data: dict[str, Any]


def safe_calculate(expression: str) -> float:
    """Safely evaluate arithmetic expressions using an AST allowlist (no `eval()`)."""
    cleaned = _THOUSANDS_COMMA_RE.sub("", expression.strip().replace("^", "**"))
    if not cleaned or len(cleaned) > 120:
        raise ValueError("Expression must be 1–120 characters.")
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Invalid arithmetic syntax.") from exc

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY_OPS:
            return float(_ALLOWED_UNARY_OPS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BIN_OPS:
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > _MAX_EXPONENT:
                raise ValueError(f"Exponent exceeds safe limit ({_MAX_EXPONENT}).")
            result = _ALLOWED_BIN_OPS[type(node.op)](left, right)
            if not math.isfinite(result):
                raise ValueError("Result is not finite.")
            return float(result)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _ALLOWED_FUNCS:
            args = [_eval(a) for a in node.args]
            result = _ALLOWED_FUNCS[node.func.id](*args)
            if not math.isfinite(result):
                raise ValueError("Result is not finite.")
            return float(result)
        raise ValueError(f"Disallowed expression construct: {type(node).__name__}")

    return round(_eval(tree), 6)


def extract_math_expression(prompt: str) -> str | None:
    """Extract a likely arithmetic expression from a user prompt."""
    for match in _MATH_EXPR_RE.finditer(prompt):
        candidate = match.group(1).strip().rstrip("?.!")
        if any(ch.isdigit() for ch in candidate) and any(op in candidate for op in "+-*/^%("):
            return candidate
    # Fallback: bare arithmetic expression containing digits & operators
    stripped = prompt.strip().rstrip("?.!")
    if re.fullmatch(r"[0-9+\-*/().^%\s]+", stripped) and any(op in stripped for op in "+-*/^%"):
        return stripped
    return None


async def tool_search_vault(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    queries: list[str],
    source_ids: list[UUID] | None = None,
    top_k: int = 8,
) -> tuple[list[RetrievedSegment], ToolExecutionRecord]:
    segments = await retrieve_multi_query_rrf(
        session,
        workspace_id=workspace_id,
        queries=queries,
        source_ids=source_ids,
        top_k=top_k,
    )
    return segments, ToolExecutionRecord(
        tool="search_vault",
        summary=f"BM25 + RRF search across {len(queries)} query(s) → {len(segments)} ranked passage(s).",
        result_count=len(segments),
        data={"queries": queries, "top_score": segments[0].score if segments else 0.0},
    )


async def tool_list_sources(
    session: AsyncSession,
    *,
    workspace_id: UUID,
) -> tuple[list[dict[str, Any]], ToolExecutionRecord]:
    rows = (
        await session.execute(
            select(Source)
            .where(Source.workspace_id == workspace_id, Source.status != "deleted")
            .order_by(Source.created_at.desc())
            .limit(25)
        )
    ).scalars().all()
    items = [
        {
            "id": str(s.id),
            "title": s.title,
            "source_type": s.source_type,
            "status": s.status,
            "size_bytes": s.size_bytes,
            "warnings": len(s.warnings_json or []) if hasattr(s, "warnings_json") else 0,
        }
        for s in rows
    ]
    return items, ToolExecutionRecord(
        tool="list_sources",
        summary=f"Inspected Knowledge Vault inventory → {len(items)} active source(s).",
        result_count=len(items),
        data={"count": len(items)},
    )


async def tool_list_claims(
    session: AsyncSession,
    *,
    workspace_id: UUID,
) -> tuple[list[dict[str, Any]], ToolExecutionRecord]:
    rows = (
        await session.execute(
            select(Claim)
            .where(Claim.workspace_id == workspace_id)
            .order_by(Claim.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    items = [
        {
            "text": c.text[:220],
            "claim_type": c.claim_type,
            "evidence_status": c.evidence_status,
        }
        for c in rows
    ]
    return items, ToolExecutionRecord(
        tool="list_claims",
        summary=f"Retrieved {len(items)} saved Evidence Claim record(s).",
        result_count=len(items),
        data={"count": len(items)},
    )
