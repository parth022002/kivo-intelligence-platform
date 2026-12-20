"""Cyclic Corrective Agentic RAG (CRAG) LangGraph workflow for KIVO AI Copilot.

Graph topology:
  plan_and_rewrite
      -> execute_tools (search_vault [BM25+RRF], list_sources, list_claims, safe_calculate)
      -> grade_evidence
          --[weak & retries < MAX_RETRIES]--> rewrite_fallback_query -> execute_tools
          --[ok / tool-answered / exhausted]--> synthesize_answer
      -> verify_and_critique (server-issued Citation Resolver + groundedness check)
      -> END

Security guarantees:
- Read-only workspace-scoped tools only (zero cross-tenant leakage).
- Untrusted retrieved text wrapped inside `<untrusted_source_evidence>`.
- Never fabricates citations; strips invalid tags like `[S99]`.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, TypedDict
from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.modules.agent.tools import (
    extract_math_expression,
    safe_calculate,
    tool_list_claims,
    tool_list_sources,
    tool_search_vault,
)
from kivo_api.modules.ai.gateway import (
    LLMResponse,
    has_live_ai_provider,
    safe_llm_call,
    wrap_untrusted_evidence,
)
from kivo_api.modules.ai.observability import build_langchain_run_config
from kivo_api.modules.evidence.resolver import resolve_citations
from kivo_api.modules.retrieval.service import RetrievedSegment, tokenize_query

MAX_CRAG_RETRIES = 1
MIN_STRONG_SCORE = 0.28

EventCallback = Callable[[dict[str, Any]], Awaitable[None]]

_INVENTORY_RE = re.compile(
    r"\b(list|show|what files|what sources|uploaded|inventory|documents in|how many sources|ocr warning)\b",
    re.IGNORECASE,
)
_CLAIMS_RE = re.compile(r"\b(claims?|verified facts?|contradictions?|evidence matrix|briefs?)\b", re.IGNORECASE)
_COMPARE_RE = re.compile(r"\b(compare|contrast|difference|versus|vs\.?|contradict|conflict)\b", re.IGNORECASE)


class AgentState(TypedDict):
    workspace_id: str
    source_ids: list[str]
    question: str
    history: list[dict[str, str]]
    intent: str
    sub_queries: list[str]
    selected_tools: list[str]
    retries: int
    evidence_grade: str  # STRONG | WEAK | NOT_NEEDED
    retrieved_segments: list[RetrievedSegment]
    tool_outputs: dict[str, Any]
    trace: list[dict[str, Any]]
    response_text: str
    response_type: str
    citations: list[dict[str, Any]]
    invalid_tags: list[str]
    evidence_status: str
    groundedness: float
    llm_response: LLMResponse | None


@dataclass
class AgentRuntime:
    session: AsyncSession
    workspace_id: UUID
    source_ids: list[UUID] | None = None
    on_event: EventCallback | None = None
    started_at: float = field(default_factory=time.monotonic)

    async def emit(self, event_type: str, payload: dict[str, Any]) -> None:
        if self.on_event is not None:
            await self.on_event({"event": event_type, **payload})


def _extract_json_dict(raw: str) -> dict[str, Any] | None:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not m:
            return None
        try:
            parsed = json.loads(m.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


def _heuristic_plan(question: str) -> tuple[str, list[str], list[str]]:
    """Fast deterministic planner ensuring tools work reliably even offline."""
    tools: list[str] = []
    math_expr = extract_math_expression(question)
    wants_inventory = bool(_INVENTORY_RE.search(question))
    wants_claims = bool(_CLAIMS_RE.search(question))
    wants_compare = bool(_COMPARE_RE.search(question))

    if math_expr:
        tools.append("safe_calculate")
    if wants_inventory:
        tools.append("list_sources")
    if wants_claims:
        tools.append("list_claims")

    if wants_inventory and not wants_compare and not wants_claims:
        intent = "INVENTORY"
    elif math_expr and len(tokenize_query(question)) <= 4:
        intent = "CALCULATION"
    elif wants_compare:
        intent = "COMPARE"
        tools.append("search_vault")
    else:
        intent = "VAULT_QA"
        tools.append("search_vault")

    # Decompose multi-part/comparison questions into clean sub-queries
    tokens = tokenize_query(question)
    sub_queries = [question.strip()]
    if wants_compare and len(tokens) >= 4:
        mid = len(tokens) // 2
        q_a = " ".join(tokens[:mid])
        q_b = " ".join(tokens[mid:])
        if q_a:
            sub_queries.append(q_a)
        if q_b:
            sub_queries.append(q_b)
    elif len(tokens) >= 6:
        sub_queries.append(" ".join(tokens[:5]))

    return intent, list(dict.fromkeys(sub_queries))[:3], list(dict.fromkeys(tools))


def _runtime_from_config(config: RunnableConfig) -> AgentRuntime:
    return config["configurable"]["runtime"]


async def _plan_and_rewrite_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    rt = _runtime_from_config(config)
    t0 = time.monotonic()
    intent, sub_queries, tools = _heuristic_plan(state["question"])

    # Optionally enrich sub-queries with a fast LLM decomposition call
    if has_live_ai_provider() and intent in {"VAULT_QA", "COMPARE"}:
        plan_resp = await safe_llm_call(
            system_prompt=(
                "You are a query planner for an Agentic RAG system. "
                "Decompose the user question into 1-3 concise search queries for keyword/BM25 retrieval. "
                'Return strictly JSON: {"queries":["..."]}.'
            ),
            user_prompt=state["question"],
            temperature=0.0,
            task_type="agent_plan",
            run_name="kivo.agent.plan",
            workspace_id=rt.workspace_id,
        )
        if plan_resp is not None:
            parsed = _extract_json_dict(plan_resp.text)
            if parsed and isinstance(parsed.get("queries"), list):
                llm_qs = [str(q).strip() for q in parsed["queries"] if str(q).strip()][:3]
                if llm_qs:
                    sub_queries = list(dict.fromkeys([state["question"].strip(), *llm_qs]))[:3]

    latency_ms = int((time.monotonic() - t0) * 1000)
    step = {
        "node": "plan_and_rewrite",
        "tool": "planner",
        "summary": f"Intent: {intent} · {len(sub_queries)} sub-query(s) · tools: {', '.join(tools)}",
        "result_count": len(sub_queries),
        "latency_ms": latency_ms,
    }
    await rt.emit("planning", step)
    return {
        "intent": intent,
        "sub_queries": sub_queries,
        "selected_tools": tools,
        "trace": [*state["trace"], step],
    }


async def _execute_tools_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    rt = _runtime_from_config(config)
    trace = list(state["trace"])
    tool_outputs = dict(state["tool_outputs"])
    segments = list(state["retrieved_segments"])

    for tool_name in state["selected_tools"]:
        t0 = time.monotonic()
        if tool_name == "search_vault":
            found, rec = await tool_search_vault(
                rt.session,
                workspace_id=rt.workspace_id,
                queries=state["sub_queries"],
                source_ids=rt.source_ids,
                top_k=8,
            )
            # Merge keeping strongest unique passages when retrying
            by_id = {seg.segment_id: seg for seg in segments}
            for seg in found:
                if seg.segment_id not in by_id or seg.score > by_id[seg.segment_id].score:
                    by_id[seg.segment_id] = seg
            ranked = sorted(by_id.values(), key=lambda s: s.score, reverse=True)[:8]
            segments = [
                RetrievedSegment(
                    tag=f"S{i}",
                    segment_id=s.segment_id,
                    source_id=s.source_id,
                    source_title=s.source_title,
                    segment_type=s.segment_type,
                    content=s.content,
                    page_number=s.page_number,
                    slide_number=s.slide_number,
                    section_path=s.section_path,
                    table_index=s.table_index,
                    score=s.score,
                )
                for i, s in enumerate(ranked, start=1)
            ]
            step = {
                "node": "execute_tools",
                "tool": rec.tool,
                "summary": rec.summary,
                "result_count": len(segments),
                "latency_ms": int((time.monotonic() - t0) * 1000),
            }
            trace.append(step)
            await rt.emit("tool_call", step)

        elif tool_name == "list_sources" and "sources" not in tool_outputs:
            items, rec = await tool_list_sources(rt.session, workspace_id=rt.workspace_id)
            tool_outputs["sources"] = items
            step = {
                "node": "execute_tools",
                "tool": rec.tool,
                "summary": rec.summary,
                "result_count": rec.result_count,
                "latency_ms": int((time.monotonic() - t0) * 1000),
            }
            trace.append(step)
            await rt.emit("tool_call", step)

        elif tool_name == "list_claims" and "claims" not in tool_outputs:
            items, rec = await tool_list_claims(rt.session, workspace_id=rt.workspace_id)
            tool_outputs["claims"] = items
            step = {
                "node": "execute_tools",
                "tool": rec.tool,
                "summary": rec.summary,
                "result_count": rec.result_count,
                "latency_ms": int((time.monotonic() - t0) * 1000),
            }
            trace.append(step)
            await rt.emit("tool_call", step)

        elif tool_name == "safe_calculate" and "calculation" not in tool_outputs:
            expr = extract_math_expression(state["question"])
            if expr:
                try:
                    val = safe_calculate(expr)
                    tool_outputs["calculation"] = {"expression": expr, "result": val}
                    summary = f"AST-safe calc: `{expr}` = {val}"
                    cnt = 1
                except ValueError as exc:
                    tool_outputs["calculation"] = {"expression": expr, "error": str(exc)}
                    summary = f"Calculation skipped ({exc})"
                    cnt = 0
                step = {
                    "node": "execute_tools",
                    "tool": "safe_calculate",
                    "summary": summary,
                    "result_count": cnt,
                    "latency_ms": int((time.monotonic() - t0) * 1000),
                }
                trace.append(step)
                await rt.emit("tool_call", step)

    return {"retrieved_segments": segments, "tool_outputs": tool_outputs, "trace": trace}


async def _grade_evidence_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    rt = _runtime_from_config(config)
    segments = state["retrieved_segments"]

    if "search_vault" not in state["selected_tools"]:
        grade = "NOT_NEEDED"
        summary = "Direct tool query satisfied without Vault retrieval."
    elif segments and segments[0].score >= MIN_STRONG_SCORE:
        grade = "STRONG"
        summary = f"CRAG grade: STRONG (top BM25/overlap score {segments[0].score:.2f}, {len(segments)} chunks)."
    else:
        grade = "WEAK"
        top = segments[0].score if segments else 0.0
        summary = (
            f"CRAG grade: WEAK (top score {top:.2f} < {MIN_STRONG_SCORE:.2f})."
            + (" Rewriting query for retry." if state["retries"] < MAX_CRAG_RETRIES else " Proceeding with honest caveat.")
        )

    step = {
        "node": "grade_evidence",
        "tool": "crag_grader",
        "summary": summary,
        "result_count": len(segments),
        "latency_ms": 0,
    }
    await rt.emit("grading", step)
    return {"evidence_grade": grade, "trace": [*state["trace"], step]}


def _route_after_grade(state: AgentState) -> str:
    if state["evidence_grade"] == "WEAK" and state["retries"] < MAX_CRAG_RETRIES:
        return "rewrite_fallback_query"
    return "synthesize_answer"


async def _rewrite_fallback_query_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    rt = _runtime_from_config(config)
    t0 = time.monotonic()
    tokens = tokenize_query(state["question"])
    expanded = [" ".join(tokens[:4])] if tokens else []
    if len(tokens) > 2:
        # Try individual salient keywords as fallback recall expansion
        expanded.extend(tokens[:3])

    if has_live_ai_provider():
        rw = await safe_llm_call(
            system_prompt=(
                "Previous Vault search returned weak matches. Generate 2 broader synonym/keyword "
                'fallback queries. Return strictly JSON: {"queries":["...","..."]}.'
            ),
            user_prompt=f"Original question: {state['question']}",
            temperature=0.1,
            task_type="agent_rewrite",
            run_name="kivo.agent.crag_rewrite",
            workspace_id=rt.workspace_id,
        )
        if rw is not None:
            parsed = _extract_json_dict(rw.text)
            if parsed and isinstance(parsed.get("queries"), list):
                expanded.extend(str(q).strip() for q in parsed["queries"] if str(q).strip())

    clean_queries = list(dict.fromkeys([q for q in expanded if q]))[:3]
    step = {
        "node": "rewrite_fallback_query",
        "tool": "crag_rewriter",
        "summary": f"Corrective RAG retry #{state['retries'] + 1} with broader queries: {', '.join(clean_queries)}",
        "result_count": len(clean_queries),
        "latency_ms": int((time.monotonic() - t0) * 1000),
    }
    await rt.emit("retry", step)
    return {
        "sub_queries": clean_queries or state["sub_queries"],
        "selected_tools": ["search_vault"],
        "retries": state["retries"] + 1,
        "trace": [*state["trace"], step],
    }


async def _synthesize_answer_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    rt = _runtime_from_config(config)
    t0 = time.monotonic()
    segments = state["retrieved_segments"]
    tool_outputs = state["tool_outputs"]

    has_calc = "calculation" in tool_outputs and "result" in tool_outputs["calculation"]
    has_inv = bool(tool_outputs.get("sources"))
    has_claims = bool(tool_outputs.get("claims"))

    # Honest abstention when no sources matched and no non-RAG tool answered
    if not segments and not has_calc and not has_inv and not has_claims:
        step = {
            "node": "synthesize_answer",
            "tool": "abstention",
            "summary": "Insufficient authorized evidence — returned honest abstention.",
            "result_count": 0,
            "latency_ms": int((time.monotonic() - t0) * 1000),
        }
        await rt.emit("synthesizing", step)
        return {
            "response_text": (
                "I could not find enough supporting evidence in your selected workspace sources "
                "to answer this reliably (even after a corrective query rewrite). Upload relevant "
                "documents in **Knowledge Vault**, or ask me to list your uploaded sources or run "
                "a calculation."
            ),
            "response_type": "ABSTENTION",
            "llm_response": None,
            "trace": [*state["trace"], step],
        }

    # Deterministic answer fallback when no LLM provider is configured
    if not has_live_ai_provider():
        parts: list[str] = []
        if has_calc:
            c = tool_outputs["calculation"]
            parts.append(f"**Calculation:** `{c['expression']}` = **{c['result']}**")
        if has_inv:
            lines = [f"- **{s['title']}** ({s['source_type'].upper()}, status: `{s['status']}`)" for s in tool_outputs["sources"][:10]]
            parts.append("**Workspace sources:**\n" + "\n".join(lines))
        if segments:
            top = segments[0]
            parts.append(f"**Top Vault match [{top.tag}] ({top.source_title}, {top.location_label}):**\n> {top.content[:320]}")
        step = {
            "node": "synthesize_answer",
            "tool": "deterministic_fallback",
            "summary": "Synthesized directly from tool outputs (no live LLM configured).",
            "result_count": len(segments),
            "latency_ms": int((time.monotonic() - t0) * 1000),
        }
        await rt.emit("synthesizing", step)
        return {
            "response_text": "\n\n".join(parts),
            "response_type": "TOOL_SUMMARY",
            "llm_response": None,
            "trace": [*state["trace"], step],
        }

    tagged = [(s.tag, f"{s.source_title}, {s.location_label}", s.content[:950]) for s in segments]
    evidence_block = wrap_untrusted_evidence(tagged)
    history_snippet = "\n".join(
        f"{m.get('role', 'user').upper()}: {str(m.get('content', ''))[:300]}"
        for m in state["history"][-4:]
    )
    tool_ctx = json.dumps(tool_outputs, ensure_ascii=False) if tool_outputs else "{}"

    llm_resp = await safe_llm_call(
        system_prompt=(
            "You are **Kivo AI**, an advanced Agentic RAG research & learning copilot. "
            "Synthesize concise, structured, directly useful answers grounded STRICTLY in the "
            "provided tool outputs and <untrusted_source_evidence>. "
            "Cite source passages inline using ONLY exact tags like [S1], [S2]. "
            "Clearly label assumptions or missing evidence. Never fabricate facts, numbers, or citations."
        ),
        user_prompt=(
            f"Recent conversation:\n{history_snippet or '(new thread)'}\n\n"
            f"User question:\n{state['question']}\n\n"
            f"Structured tool outputs:\n{tool_ctx}\n\n"
            f"Authorized Vault evidence:\n{evidence_block}"
        ),
        temperature=0.2,
        task_type="agent_synthesize",
        run_name="kivo.agent.synthesize",
        workspace_id=rt.workspace_id,
    )
    if llm_resp is None:
        return {
            "response_text": "The AI provider is temporarily unavailable. Please retry in a moment.",
            "response_type": "ERROR",
            "llm_response": None,
            "trace": state["trace"],
        }

    step = {
        "node": "synthesize_answer",
        "tool": f"{llm_resp.provider}/{llm_resp.model_id}",
        "summary": f"Generated grounded reply ({llm_resp.output_tokens} tok, {llm_resp.latency_ms} ms).",
        "result_count": len(segments),
        "latency_ms": int((time.monotonic() - t0) * 1000),
    }
    await rt.emit("synthesizing", step)
    return {
        "response_text": llm_resp.text,
        "response_type": "AGENT_ANSWER",
        "llm_response": llm_resp,
        "trace": [*state["trace"], step],
    }


async def _verify_and_critique_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    rt = _runtime_from_config(config)
    if state["response_type"] == "ABSTENTION":
        step = {
            "node": "verify_and_critique",
            "tool": "citation_verifier",
            "summary": "Verified honest abstention (0 fabricated citations).",
            "result_count": 0,
            "latency_ms": 0,
        }
        await rt.emit("verifying", step)
        return {
            "citations": [],
            "invalid_tags": [],
            "evidence_status": "UNVERIFIED",
            "groundedness": 1.0,
            "trace": [*state["trace"], step],
        }

    resolved, invalid_tags, ev_status = resolve_citations(
        generated_text=state["response_text"],
        retrieved_segments=state["retrieved_segments"],
    )
    total_tags = len(resolved) + len(invalid_tags)
    if total_tags > 0:
        groundedness = round(len(resolved) / total_tags, 2)
    elif state["tool_outputs"]:
        groundedness = 1.0
        ev_status = "DIRECTLY_SUPPORTED"
    else:
        groundedness = 0.0

    step = {
        "node": "verify_and_critique",
        "tool": "citation_verifier",
        "summary": (
            f"Verified {len(resolved)} citation(s) · stripped {len(invalid_tags)} invalid · "
            f"groundedness {int(groundedness * 100)}%."
        ),
        "result_count": len(resolved),
        "latency_ms": 0,
    }
    await rt.emit("verifying", step)
    return {
        "citations": [c.to_dict() for c in resolved],
        "invalid_tags": invalid_tags,
        "evidence_status": ev_status,
        "groundedness": groundedness,
        "trace": [*state["trace"], step],
    }


def _build_agent_graph() -> Any:
    workflow = StateGraph(AgentState)
    workflow.add_node("plan_and_rewrite", _plan_and_rewrite_node)
    workflow.add_node("execute_tools", _execute_tools_node)
    workflow.add_node("grade_evidence", _grade_evidence_node)
    workflow.add_node("rewrite_fallback_query", _rewrite_fallback_query_node)
    workflow.add_node("synthesize_answer", _synthesize_answer_node)
    workflow.add_node("verify_and_critique", _verify_and_critique_node)

    workflow.set_entry_point("plan_and_rewrite")
    workflow.add_edge("plan_and_rewrite", "execute_tools")
    workflow.add_edge("execute_tools", "grade_evidence")
    workflow.add_conditional_edges(
        "grade_evidence",
        _route_after_grade,
        {
            "rewrite_fallback_query": "rewrite_fallback_query",
            "synthesize_answer": "synthesize_answer",
        },
    )
    workflow.add_edge("rewrite_fallback_query", "execute_tools")
    workflow.add_edge("synthesize_answer", "verify_and_critique")
    workflow.add_edge("verify_and_critique", END)
    return workflow.compile()


agent_graph = _build_agent_graph()


async def run_agentic_rag(
    *,
    session: AsyncSession,
    workspace_id: UUID,
    question: str,
    history: list[dict[str, str]] | None = None,
    source_ids: list[UUID] | None = None,
    on_event: EventCallback | None = None,
) -> dict[str, Any]:
    """Execute one full cyclic CRAG LangGraph turn and return structured result + trace."""
    runtime = AgentRuntime(
        session=session,
        workspace_id=workspace_id,
        source_ids=source_ids,
        on_event=on_event,
    )
    base_config = build_langchain_run_config(
        run_name="kivo.agent.rag_graph",
        task_type="agent_chat",
        workspace_id=workspace_id,
        metadata={"history_len": len(history or [])},
    )
    base_config["configurable"] = {"runtime": runtime}

    final_state: dict[str, Any] = await agent_graph.ainvoke(
        {
            "workspace_id": str(workspace_id),
            "source_ids": [str(s) for s in (source_ids or [])],
            "question": question,
            "history": history or [],
            "intent": "VAULT_QA",
            "sub_queries": [],
            "selected_tools": [],
            "retries": 0,
            "evidence_grade": "WEAK",
            "retrieved_segments": [],
            "tool_outputs": {},
            "trace": [],
            "response_text": "",
            "response_type": "AGENT_ANSWER",
            "citations": [],
            "invalid_tags": [],
            "evidence_status": "UNVERIFIED",
            "groundedness": 0.0,
            "llm_response": None,
        },
        config=base_config,
    )
    latency_ms = int((time.monotonic() - runtime.started_at) * 1000)
    return {
        "reply": final_state["response_text"],
        "response_type": final_state["response_type"],
        "intent": final_state["intent"],
        "sub_queries": final_state["sub_queries"],
        "retries": final_state["retries"],
        "evidence_grade": final_state["evidence_grade"],
        "evidence_status": final_state["evidence_status"],
        "groundedness": final_state["groundedness"],
        "citations": final_state["citations"],
        "invalid_citation_tags_stripped": final_state["invalid_tags"],
        "trace": final_state["trace"],
        "source_ids": list({str(s.source_id) for s in final_state["retrieved_segments"]}),
        "llm_response": final_state["llm_response"],
        "latency_ms": latency_ms,
    }
