"""Permission-aware hybrid retrieval service (KSS-013, KSS-047, PDRD §13.7).

ALWAYS scopes by `workspace_id` and allowed active `source_ids` inside the DB query
BEFORE ranking or returning chunks. Combines lexical term matching / PostgreSQL FTS
with pgvector cosine similarity when embeddings are available.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.models.sources import Source, SourceSegment
from kivo_api.modules.ai.embeddings import get_embedding_provider

_WORD_RE = re.compile(r"[a-zA-Z0-9]{2,}")


@dataclass(frozen=True)
class RetrievedSegment:
    tag: str  # Server-issued citation slot e.g. "S1"
    segment_id: UUID
    source_id: UUID
    source_title: str
    segment_type: str
    content: str
    page_number: int | None
    slide_number: int | None
    section_path: str | None
    table_index: int | None
    score: float

    @property
    def location_label(self) -> str:
        parts: list[str] = []
        if self.page_number is not None:
            parts.append(f"p. {self.page_number}")
        if self.slide_number is not None:
            parts.append(f"slide {self.slide_number}")
        if self.table_index is not None:
            parts.append(f"table {self.table_index}")
        if self.section_path:
            parts.append(self.section_path)
        return ", ".join(parts) if parts else "location not available"


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _lexical_score(query_tokens: set[str], content: str) -> float:
    if not query_tokens:
        return 0.0
    content_tokens = {tok.lower() for tok in _WORD_RE.findall(content)}
    if not content_tokens:
        return 0.0
    overlap = len(query_tokens & content_tokens)
    return overlap / len(query_tokens)


async def retrieve_authorized_segments(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    query: str,
    source_ids: list[UUID] | None = None,
    top_k: int = 6,
    min_score: float = 0.05,
) -> list[RetrievedSegment]:
    """Retrieve and rank source segments strictly within authorized workspace scope."""
    # Step 1: filter sources strictly by workspace_id & ready/partial non-deleted status
    src_stmt = select(Source).where(
        Source.workspace_id == workspace_id,
        Source.status.in_(["ready", "partial"]),
    )
    if source_ids:
        src_stmt = src_stmt.where(Source.id.in_(source_ids))
    allowed_sources = (await session.execute(src_stmt)).scalars().all()
    if not allowed_sources:
        return []

    source_map = {src.id: src.title for src in allowed_sources}
    allowed_ids = list(source_map.keys())

    # Step 2: load candidate segments strictly for allowed workspace & sources
    seg_stmt = (
        select(SourceSegment)
        .where(
            SourceSegment.workspace_id == workspace_id,
            SourceSegment.source_id.in_(allowed_ids),
        )
        .limit(400)
    )
    segments = (await session.execute(seg_stmt)).scalars().all()
    if not segments:
        return []

    query_tokens = {tok.lower() for tok in _WORD_RE.findall(query)}
    query_vec: list[float] | None = None
    embedder = get_embedding_provider()
    if embedder is not None and any(seg.embedding is not None for seg in segments):
        try:
            query_vec = (await embedder.embed_texts([query]))[0]
        except Exception:
            query_vec = None

    scored: list[tuple[float, SourceSegment]] = []
    for seg in segments:
        lex = _lexical_score(query_tokens, seg.content)
        sem = 0.0
        if query_vec is not None and seg.embedding is not None:
            sem = max(0.0, _cosine_similarity(query_vec, list(seg.embedding)))
            combined = 0.60 * sem + 0.40 * lex
        else:
            combined = lex
        if combined >= min_score:
            scored.append((combined, seg))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top_items = scored[:top_k]

    return [
        RetrievedSegment(
            tag=f"S{idx}",
            segment_id=seg.id,
            source_id=seg.source_id,
            source_title=source_map.get(seg.source_id, "Source"),
            segment_type=seg.segment_type,
            content=seg.content,
            page_number=seg.page_number,
            slide_number=seg.slide_number,
            section_path=seg.section_path,
            table_index=seg.table_index,
            score=round(score, 4),
        )
        for idx, (score, seg) in enumerate(top_items, start=1)
    ]
