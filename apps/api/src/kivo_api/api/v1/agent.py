"""Agentic AI & Agentic RAG Copilot endpoints (JSON + Server-Sent Events streaming).

Persists conversation threads cleanly inside `Artifact(artifact_type="agent_thread")`
with full FORCE RLS isolation — zero schema migration required.
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.authz import Permission, require_workspace_permission
from kivo_api.core.config import settings
from kivo_api.core.database import get_db
from kivo_api.core.errors import KivoError
from kivo_api.core.rate_limit import enforce_rate_limit
from kivo_api.core.security import AuthenticatedPrincipal, require_user
from kivo_api.models.platform import Artifact
from kivo_api.modules.agent.graph import run_agentic_rag
from kivo_api.modules.ai.gateway import record_ai_run
from kivo_api.modules.audit.service import record_audit_event

router = APIRouter(prefix="/agent", tags=["agentic-ai"])


class AgentChatIn(BaseModel):
    workspace_id: UUID
    message: str = Field(min_length=1, max_length=2000)
    thread_id: UUID | None = None
    source_ids: list[UUID] | None = None


def _serialize_thread_summary(art: Artifact) -> dict[str, Any]:
    meta = art.metadata_json or {}
    messages = meta.get("messages") or []
    return {
        "id": str(art.id),
        "workspace_id": str(art.workspace_id),
        "title": art.title,
        "message_count": len(messages),
        "updated_at": art.updated_at.isoformat(),
        "created_at": art.created_at.isoformat(),
    }


def _serialize_thread_detail(art: Artifact) -> dict[str, Any]:
    meta = art.metadata_json or {}
    return {
        **_serialize_thread_summary(art),
        "messages": meta.get("messages") or [],
    }


async def _load_or_create_thread(
    session: AsyncSession,
    *,
    workspace_id: UUID,
    user_id: UUID,
    thread_id: UUID | None,
    first_message: str,
) -> tuple[Artifact, list[dict[str, Any]]]:
    if thread_id is not None:
        art = (
            await session.execute(
                select(Artifact).where(
                    Artifact.id == thread_id,
                    Artifact.workspace_id == workspace_id,
                    Artifact.artifact_type == "agent_thread",
                )
            )
        ).scalar_one_or_none()
        if art is None:
            raise KivoError("NOT_FOUND", "Chat thread not found.", status.HTTP_404_NOT_FOUND)
        return art, list((art.metadata_json or {}).get("messages") or [])

    title = first_message.strip()[:72] or "New Agentic Chat"
    art = Artifact(
        workspace_id=workspace_id,
        created_by=user_id,
        artifact_type="agent_thread",
        title=title,
        content_markdown="",
        is_ai_assisted=True,
        metadata_json={"messages": []},
    )
    session.add(art)
    await session.flush()
    return art, []


async def _persist_turn(
    session: AsyncSession,
    *,
    art: Artifact,
    messages: list[dict[str, Any]],
    workspace_id: UUID,
    user_id: UUID,
    user_message: str,
    result: dict[str, Any],
) -> dict[str, Any]:
    now = datetime.now(UTC).isoformat()
    assistant_msg = {
        "role": "assistant",
        "content": result["reply"],
        "response_type": result["response_type"],
        "intent": result["intent"],
        "sub_queries": result["sub_queries"],
        "retries": result["retries"],
        "evidence_grade": result["evidence_grade"],
        "evidence_status": result["evidence_status"],
        "groundedness": result["groundedness"],
        "citations": result["citations"],
        "invalid_citation_tags_stripped": result["invalid_citation_tags_stripped"],
        "trace": result["trace"],
        "latency_ms": result["latency_ms"],
        "created_at": now,
    }
    updated_messages = [
        *messages,
        {"role": "user", "content": user_message, "created_at": now},
        assistant_msg,
    ]
    art.metadata_json = {"messages": updated_messages}
    art.content_markdown = result["reply"]
    art.source_ids_json = list(set([*(art.source_ids_json or []), *result["source_ids"]]))

    if result.get("llm_response") is not None:
        ai_run = await record_ai_run(
            session,
            workspace_id=workspace_id,
            user_id=user_id,
            task_type="agent_chat",
            response=result["llm_response"],
            source_ids=result["source_ids"],
            verifier_status=result["evidence_status"],
        )
        art.ai_run_id = ai_run.id

    await record_audit_event(
        session,
        workspace_id=workspace_id,
        actor_user_id=user_id,
        action="agent_chat.turn",
        resource_type="artifact",
        resource_id=art.id,
        metadata={
            "intent": result["intent"],
            "retries": result["retries"],
            "evidence_status": result["evidence_status"],
            "citation_count": len(result["citations"]),
        },
    )
    await session.commit()
    return {"thread_id": str(art.id), "title": art.title, "message": assistant_msg}


@router.get("/threads")
async def list_agent_threads(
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
            .where(Artifact.workspace_id == workspace_id, Artifact.artifact_type == "agent_thread")
            .order_by(Artifact.updated_at.desc())
            .limit(40)
        )
    ).scalars().all()
    return {"items": [_serialize_thread_summary(r) for r in rows]}


@router.get("/threads/{thread_id}")
async def get_agent_thread(
    thread_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    art = (
        await session.execute(
            select(Artifact).where(
                Artifact.id == thread_id, Artifact.artifact_type == "agent_thread"
            )
        )
    ).scalar_one_or_none()
    if art is None:
        raise KivoError("NOT_FOUND", "Chat thread not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=art.workspace_id, user_id=user.user_id, permission=Permission.READ
    )
    return _serialize_thread_detail(art)


@router.delete("/threads/{thread_id}")
async def delete_agent_thread(
    thread_id: UUID,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    art = (
        await session.execute(
            select(Artifact).where(
                Artifact.id == thread_id, Artifact.artifact_type == "agent_thread"
            )
        )
    ).scalar_one_or_none()
    if art is None:
        raise KivoError("NOT_FOUND", "Chat thread not found.", status.HTTP_404_NOT_FOUND)
    await require_workspace_permission(
        session, workspace_id=art.workspace_id, user_id=user.user_id, permission=Permission.WRITE
    )
    await session.delete(art)
    await session.commit()
    return {"status": "deleted", "id": str(thread_id)}


@router.post("/chat")
async def agent_chat(
    body: AgentChatIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.RUN_AI
    )
    await enforce_rate_limit(
        key=f"agent:{body.workspace_id}:{user.user_id}",
        limit=settings.rate_limit_ai_per_min,
    )
    art, messages = await _load_or_create_thread(
        session,
        workspace_id=body.workspace_id,
        user_id=user.user_id,
        thread_id=body.thread_id,
        first_message=body.message,
    )
    history = [{"role": m["role"], "content": m["content"]} for m in messages[-6:]]
    result = await run_agentic_rag(
        session=session,
        workspace_id=body.workspace_id,
        question=body.message.strip(),
        history=history,
        source_ids=body.source_ids,
    )
    return await _persist_turn(
        session,
        art=art,
        messages=messages,
        workspace_id=body.workspace_id,
        user_id=user.user_id,
        user_message=body.message.strip(),
        result=result,
    )


@router.post("/chat/stream")
async def agent_chat_stream(
    body: AgentChatIn,
    user: AuthenticatedPrincipal = Depends(require_user),
    session: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Stream live Agentic RAG execution trace steps + final verified answer via SSE."""
    await require_workspace_permission(
        session, workspace_id=body.workspace_id, user_id=user.user_id, permission=Permission.RUN_AI
    )
    await enforce_rate_limit(
        key=f"agent:{body.workspace_id}:{user.user_id}",
        limit=settings.rate_limit_ai_per_min,
    )
    art, messages = await _load_or_create_thread(
        session,
        workspace_id=body.workspace_id,
        user_id=user.user_id,
        thread_id=body.thread_id,
        first_message=body.message,
    )
    history = [{"role": m["role"], "content": m["content"]} for m in messages[-6:]]
    queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    async def on_event(evt: dict[str, Any]) -> None:
        await queue.put(evt)

    async def _sse_gen():
        async def _worker() -> None:
            try:
                result = await run_agentic_rag(
                    session=session,
                    workspace_id=body.workspace_id,
                    question=body.message.strip(),
                    history=history,
                    source_ids=body.source_ids,
                    on_event=on_event,
                )
                saved = await _persist_turn(
                    session,
                    art=art,
                    messages=messages,
                    workspace_id=body.workspace_id,
                    user_id=user.user_id,
                    user_message=body.message.strip(),
                    result=result,
                )
                await queue.put({"event": "done", **saved})
            except Exception as exc:
                await queue.put({"event": "error", "message": f"Agent error: {type(exc).__name__}"})
            finally:
                await queue.put(None)

        task = asyncio.create_task(_worker())
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                event_name = item.get("event", "message")
                yield f"event: {event_name}\ndata: {json.dumps(item, ensure_ascii=False)}\n\n"
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(
        _sse_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
