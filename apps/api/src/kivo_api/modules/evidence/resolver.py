"""Server-issued Citation Resolver (KIV-EVD-002, KSS-050).

Models may ONLY cite bracketed server-issued slot tags (e.g. `[S1]`, `[S2]`).
This resolver strips any unknown/fabricated tags and maps valid tags strictly
to verified `RetrievedSegment` records inside the authorized workspace.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from kivo_api.modules.retrieval.service import RetrievedSegment

_CITATION_TAG_RE = re.compile(r"\[(S\d+)\]")


@dataclass(frozen=True)
class ResolvedCitation:
    tag: str
    segment_id: str
    source_id: str
    source_title: str
    page_number: int | None
    slide_number: int | None
    section_path: str | None
    table_index: int | None
    location_label: str
    excerpt: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "tag": self.tag,
            "segment_id": self.segment_id,
            "source_id": self.source_id,
            "source_title": self.source_title,
            "page_number": self.page_number,
            "slide_number": self.slide_number,
            "section_path": self.section_path,
            "table_index": self.table_index,
            "location_label": self.location_label,
            "excerpt": self.excerpt,
        }


def resolve_citations(
    *, generated_text: str, retrieved_segments: list[RetrievedSegment]
) -> tuple[list[ResolvedCitation], list[str], str]:
    """Resolve citations from model text against authorized retrieved segments.

    Returns:
      (resolved_citations, invalid_tags, evidence_status)
    """
    allowed = {seg.tag: seg for seg in retrieved_segments}
    cited_tags = list(dict.fromkeys(_CITATION_TAG_RE.findall(generated_text)))

    resolved: list[ResolvedCitation] = []
    invalid_tags: list[str] = []

    for tag in cited_tags:
        seg = allowed.get(tag)
        if seg is None:
            invalid_tags.append(tag)
            continue
        excerpt = seg.content[:240].strip()
        if len(seg.content) > 240:
            excerpt += "..."
        resolved.append(
            ResolvedCitation(
                tag=tag,
                segment_id=str(seg.segment_id),
                source_id=str(seg.source_id),
                source_title=seg.source_title,
                page_number=seg.page_number,
                slide_number=seg.slide_number,
                section_path=seg.section_path,
                table_index=seg.table_index,
                location_label=seg.location_label,
                excerpt=excerpt,
            )
        )

    if not retrieved_segments:
        status = "UNVERIFIED"
    elif invalid_tags and not resolved:
        status = "UNVERIFIED"
    elif resolved and not invalid_tags:
        status = "DIRECTLY_SUPPORTED"
    elif resolved and invalid_tags:
        status = "PARTIALLY_SUPPORTED"
    else:
        status = "INFERRED"

    return resolved, invalid_tags, status
