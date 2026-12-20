"""Permission-aware hybrid retrieval service with BM25 & Reciprocal Rank Fusion (RRF).

Implements KSS-013, KSS-047, and PDRD §13.7:
- ALWAYS scopes by `workspace_id` and allowed active non-deleted `source_ids`
  inside the DB query BEFORE ranking or returning chunks.
- Combines BM25-style IDF term-frequency scoring, phrase bonus, optional pgvector
  cosine similarity, and multi-query Reciprocal Rank Fusion (`RRF_K = 60`).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.models.sources import Source, SourceSegment
from kivo_api.modules.ai.embeddings import get_embedding_provider

_WORD_RE = re.compile(r"[a-zA-Z0-9]{2,}")
_STOPWORDS = frozenset(
    {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
        "into", "about", "above", "below", "between", "have", "has", "had", "not",
        "but", "you", "your", "can", "could", "should", "would", "will", "just",
        "tell", "give", "show", "explain", "does", "did", "been", "being", "than",
        "then", "also", "more", "some", "such", "only", "very", "its", "our", "their",
    }
)

BM25_K1 = 1.5
BM25_B = 0.75
RRF_K = 60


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


def tokenize_query(text: str) -> list[str]:
    """Extract normalized non-stopword tokens (falls back to all tokens if empty)."""
    raw = [tok.lower() for tok in _WORD_RE.findall(text)]
    filtered = [t for t in raw if t not in _STOPWORDS]
    return filtered or raw


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _bm25_scores(
    query_tokens: list[str],
    raw_query: str,
    doc_tokens_list: list[list[str]],
    raw_docs: list[str],
) -> list[float]:
    """Compute Okapi BM25 scores + exact phrase boost across candidate segments."""
    n_docs = len(doc_tokens_list)
    if n_docs == 0 or not query_tokens:
        return [0.0] * n_docs

    unique_q = list(dict.fromkeys(query_tokens))
    doc_counters = [Counter(dt) for dt in doc_tokens_list]
    avg_dl = sum(len(dt) for dt in doc_tokens_list) / max(1, n_docs) or 1.0
    df: dict[str, int] = {
        term: sum(1 for c in doc_counters if c.get(term, 0) > 0) for term in unique_q
    }
    phrase = " ".join(unique_q[:4])
    has_phrase_check = len(unique_q) >= 2 and len(phrase) >= 6
    raw_query_lower = raw_query.strip().lower()

    scores: list[float] = []
    for idx, counter in enumerate(doc_counters):
        dl = len(doc_tokens_list[idx]) or 1
        s = 0.0
        for term in unique_q:
            tf = counter.get(term, 0)
            if tf == 0:
                continue
            term_df = df[term]
            # Smoothed IDF stays positive even for small single-document workspaces
            idf = math.log(1.0 + (n_docs - term_df + 0.5) / (term_df + 0.5))
            denom = tf + BM25_K1 * (1.0 - BM25_B + BM25_B * (dl / avg_dl))
            s += idf * ((tf * (BM25_K1 + 1.0)) / denom)
        if has_phrase_check and s > 0:
            doc_lower = raw_docs[idx].lower()
            if raw_query_lower in doc_lower or phrase in doc_lower:
                s *= 1.25
        scores.append(s)
    return scores


def reciprocal_rank_fuse(rankings: list[list[UUID]], k: int = RRF_K) -> dict[UUID, float]:
    """Fuse multiple ranked ID lists via Reciprocal Rank Fusion."""
    fused: dict[UUID, float] = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            fused[item_id] = fused.get(item_id, 0.0) + 1.0 / (k + rank)
    return fused


def _normalize_score(raw_bm25: float, overlap_ratio: float) -> float:
    """Map BM25 + lexical coverage cleanly into [0.0, 1.0] for CRAG gating."""
    if raw_bm25 <= 0.0 and overlap_ratio <= 0.0:
        return 0.0
    bm25_norm = raw_bm25 / (raw_bm25 + 1.2)
    return min(1.0, 0.60 * bm25_norm + 0.40 * overlap_ratio)


def _to_retrieved_segment(
    idx: int, score: float, seg: SourceSegment, source_map: dict[UUID, str]
) -> RetrievedSegment:
    return RetrievedSegment(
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


async def _load_authorized_candidates(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    source_ids: list[UUID] | None,
) -> tuple[dict[UUID, str], list[SourceSegment]]:
    src_stmt = select(Source).where(
        Source.workspace_id == workspace_id,
        Source.status.in_(["ready", "partial"]),
    )
    if source_ids:
        src_stmt = src_stmt.where(Source.id.in_(source_ids))
    allowed_sources = (await session.execute(src_stmt)).scalars().all()
    if not allowed_sources:
        return {}, []

    source_map = {src.id: src.title for src in allowed_sources}
    seg_stmt = (
        select(SourceSegment)
        .where(
            SourceSegment.workspace_id == workspace_id,
            SourceSegment.source_id.in_(list(source_map.keys())),
        )
        .limit(600)
    )
    segments = (await session.execute(seg_stmt)).scalars().all()
    return source_map, list(segments)


async def retrieve_authorized_segments(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    query: str,
    source_ids: list[UUID] | None = None,
    top_k: int = 6,
    min_score: float = 0.08,
) -> list[RetrievedSegment]:
    """Retrieve and rank source segments strictly within authorized workspace scope."""
    source_map, segments = await _load_authorized_candidates(
        session, workspace_id=workspace_id, source_ids=source_ids
    )
    if not segments:
        return []

    query_tokens = tokenize_query(query)
    if not query_tokens:
        return []
    q_set = set(query_tokens)

    raw_docs = [seg.content for seg in segments]
    doc_tokens_list = [[t.lower() for t in _WORD_RE.findall(doc)] for doc in raw_docs]
    bm25_vals = _bm25_scores(query_tokens, query, doc_tokens_list, raw_docs)

    query_vec: list[float] | None = None
    embedder = get_embedding_provider()
    if embedder is not None and any(seg.embedding is not None for seg in segments):
        try:
            query_vec = (await embedder.embed_texts([query]))[0]
        except Exception:
            query_vec = None

    scored: list[tuple[float, SourceSegment]] = []
    for seg, raw_bm25, dt in zip(segments, bm25_vals, doc_tokens_list, strict=False):
        overlap = len(q_set & set(dt)) / len(q_set)
        norm_lex = _normalize_score(raw_bm25, overlap)
        if query_vec is not None and seg.embedding is not None:
            sem = max(0.0, _cosine_similarity(query_vec, list(seg.embedding)))
            combined = 0.55 * sem + 0.45 * norm_lex
        else:
            combined = norm_lex
        if combined >= min_score:
            scored.append((combined, seg))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        _to_retrieved_segment(idx, score, seg, source_map)
        for idx, (score, seg) in enumerate(scored[:top_k], start=1)
    ]


async def retrieve_multi_query_rrf(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    queries: list[str],
    source_ids: list[UUID] | None = None,
    top_k: int = 8,
    min_score: float = 0.08,
) -> list[RetrievedSegment]:
    """Multi-query BM25 retrieval fused via Reciprocal Rank Fusion (for Agentic RAG)."""
    clean_queries = [q.strip() for q in queries if q and q.strip()]
    if not clean_queries:
        return []

    source_map, segments = await _load_authorized_candidates(
        session, workspace_id=workspace_id, source_ids=source_ids
    )
    if not segments:
        return []

    seg_by_id = {seg.id: seg for seg in segments}
    raw_docs = [seg.content for seg in segments]
    doc_tokens_list = [[t.lower() for t in _WORD_RE.findall(doc)] for doc in raw_docs]

    rankings: list[list[UUID]] = []
    best_norm_score: dict[UUID, float] = {}

    for q in clean_queries[:4]:
        q_tokens = tokenize_query(q)
        if not q_tokens:
            continue
        q_set = set(q_tokens)
        bm25_vals = _bm25_scores(q_tokens, q, doc_tokens_list, raw_docs)
        per_q: list[tuple[float, UUID]] = []
        for seg, raw_b, dt in zip(segments, bm25_vals, doc_tokens_list, strict=False):
            overlap = len(q_set & set(dt)) / len(q_set)
            norm = _normalize_score(raw_b, overlap)
            if norm >= min_score:
                per_q.append((norm, seg.id))
                if norm > best_norm_score.get(seg.id, 0.0):
                    best_norm_score[seg.id] = norm
        per_q.sort(key=lambda pair: pair[0], reverse=True)
        if per_q:
            rankings.append([sid for _, sid in per_q[: top_k * 2]])

    if not rankings:
        return []

    rrf_scores = reciprocal_rank_fuse(rankings)
    ordered_ids = sorted(
        rrf_scores.keys(),
        key=lambda sid: (rrf_scores[sid], best_norm_score.get(sid, 0.0)),
        reverse=True,
    )[:top_k]

    return [
        _to_retrieved_segment(idx, best_norm_score.get(sid, 0.0), seg_by_id[sid], source_map)
        for idx, sid in enumerate(ordered_ids, start=1)
    ]
