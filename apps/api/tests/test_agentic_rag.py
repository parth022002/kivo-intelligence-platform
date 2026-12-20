"""Tests for KIVO Agentic AI, cyclic CRAG LangGraph RAG, BM25+RRF, AST calc, and SSE."""

from __future__ import annotations

import uuid

import pymupdf as fitz
import pytest
from conftest import make_jwt

from kivo_api.modules.agent.tools import extract_math_expression, safe_calculate
from kivo_api.modules.ai.gateway import LLMResponse, set_llm_provider_override
from kivo_api.modules.retrieval.service import reciprocal_rank_fuse


class FakeAgentLLM:
    def __init__(self, reply: str) -> None:
        self._reply = reply

    async def generate(self, *, system_prompt, user_prompt, model_id=None, temperature=0.2):
        # Return valid query plan JSON when called by planner/rewriter nodes
        if "query planner" in system_prompt.lower() or "broader synonym" in system_prompt.lower():
            return LLMResponse(
                text='{"queries": ["net present value", "discount rate"]}',
                provider="fake",
                model_id="fake-plan",
                input_tokens=20,
                output_tokens=15,
                latency_ms=5,
            )
        return LLMResponse(
            text=self._reply,
            provider="fake",
            model_id="fake-synth",
            input_tokens=40,
            output_tokens=50,
            latency_ms=10,
        )


def _auth(rsa_key, sub: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_jwt(rsa_key, sub=sub)}"}


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    p = doc.new_page()
    p.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_safe_calculate_allows_math_and_blocks_code_execution() -> None:
    assert safe_calculate("(1000 * 1.1^2) - 500") == 710.0
    assert safe_calculate("sqrt(144) + max(2, 5)") == 17.0
    assert extract_math_expression("calculate (250 * 4) / 2") == "(250 * 4) / 2"

    for bad in ("__import__('os').system('ls')", "open('/etc/passwd')", "2 ** 500", "a + b"):
        with pytest.raises(ValueError):
            safe_calculate(bad)


def test_reciprocal_rank_fuse_boosts_consensus_documents() -> None:
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    fused = reciprocal_rank_fuse([[a, b], [b, c]])
    # `b` appears in both lists so its RRF score beats single-list items
    assert fused[b] > fused[a]
    assert fused[a] > fused[c]


async def test_agent_rag_crag_retry_citations_and_isolation(client) -> None:
    http, rsa_key, _ = client
    h_owner = _auth(rsa_key, "agent_owner")
    h_other = _auth(rsa_key, "agent_other")

    ws_id = (await http.post("/api/v1/workspaces", json={"name": "Agent WS"}, headers=h_owner)).json()["id"]

    # 1. Empty workspace -> CRAG retry -> honest abstention
    set_llm_provider_override(FakeAgentLLM("No relevant sources exist."))
    try:
        r_empty = await http.post(
            "/api/v1/agent/chat",
            json={"workspace_id": ws_id, "message": "Explain dark matter halos."},
            headers=h_owner,
        )
    finally:
        set_llm_provider_override(None)
    assert r_empty.status_code == 200
    msg_empty = r_empty.json()["message"]
    assert msg_empty["response_type"] == "ABSTENTION"
    assert msg_empty["retries"] == 1
    assert any(s["node"] == "rewrite_fallback_query" for s in msg_empty["trace"])

    # 2. Upload real PDF
    pdf = _make_pdf("Net Present Value (NPV) measures discounted cash inflows minus initial investment.")
    r_up = await http.post(
        "/api/v1/sources/direct-upload",
        data={"workspace_id": ws_id, "title": "Finance Notes", "rights_confirmation": "true"},
        files={"file": ("fin.pdf", pdf, "application/pdf")},
        headers=h_owner,
    )
    assert r_up.status_code == 201

    # 3. Grounded answer with fabricated [S99] stripped + calc tool
    set_llm_provider_override(FakeAgentLLM("NPV evaluates discounted cash flows [S1] (ignoring [S99])."))
    try:
        r_chat = await http.post(
            "/api/v1/agent/chat",
            json={
                "workspace_id": ws_id,
                "message": "What is Net Present Value and calculate 100 * 1.1^2?",
                "thread_id": r_empty.json()["thread_id"],
            },
            headers=h_owner,
        )
        assert r_chat.status_code == 200
        body = r_chat.json()
        msg = body["message"]
        assert msg["evidence_status"] == "PARTIALLY_SUPPORTED"
        assert "S99" in msg["invalid_citation_tags_stripped"]
        assert len(msg["citations"]) == 1
        assert any(s["tool"] == "safe_calculate" for s in msg["trace"])
        thread_id = body["thread_id"]
    finally:
        set_llm_provider_override(None)

    # 4. List & detail + cross-tenant IDOR denial
    r_list = await http.get(f"/api/v1/agent/threads?workspace_id={ws_id}", headers=h_owner)
    assert r_list.status_code == 200 and len(r_list.json()["items"]) == 1
    assert r_list.json()["items"][0]["message_count"] == 4

    r_idor = await http.get(f"/api/v1/agent/threads/{thread_id}", headers=h_other)
    assert r_idor.status_code == 404

    # 5. SSE streaming endpoint
    r_sse = await http.post(
        "/api/v1/agent/chat/stream",
        json={"workspace_id": ws_id, "message": "List uploaded sources in this workspace"},
        headers=h_owner,
    )
    assert r_sse.status_code == 200
    assert "text/event-stream" in r_sse.headers["content-type"]
    sse_text = r_sse.text
    assert "event: planning" in sse_text
    assert "event: tool_call" in sse_text
    assert "event: done" in sse_text

    # 6. Delete thread cleanly
    r_del = await http.delete(f"/api/v1/agent/threads/{thread_id}", headers=h_owner)
    assert r_del.status_code == 200
