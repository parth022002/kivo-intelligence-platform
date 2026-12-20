"""LangGraph stateful workflow for Kivo Learn Tutor (KIV-LRN-005, KIV-LRN-006).

Stages:
  1. assemble_context  — wraps server-retrieved segments in untrusted delimiters
  2. generate_reply    — calls provider-neutral LLM gateway (mode-aware) OR honest
                         unconfigured notice / abstention when no sources match
  3. verify_citations  — runs server-issued Citation Resolver; strips invalid tags

Does NOT invent citations or bypass workspace permissions.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph

from kivo_api.modules.ai.gateway import (
    LLMResponse,
    has_live_ai_provider,
    safe_llm_call,
    wrap_untrusted_evidence,
)
from kivo_api.modules.evidence.resolver import ResolvedCitation, resolve_citations
from kivo_api.modules.retrieval.service import RetrievedSegment

MODE_INSTRUCTIONS: dict[str, str] = {
    "TUTOR": (
        "Default HINT-FIRST tutor mode. Do NOT immediately dump the full final answer. "
        "Acknowledge the learner's question, give 1 concise grounding clue from the evidence "
        "with a citation tag (e.g. [S1]), and ask ONE focused guiding question so the learner "
        "attempts reasoning first."
    ),
    "GUIDED": (
        "Guided explanation mode. Break the concept into 2–4 clear steps grounded in the "
        "evidence with citation tags ([S1], etc.). End with one short comprehension check."
    ),
    "WORKED_EXAMPLE": (
        "Worked example mode. Walk step by step through one source-grounded example, "
        "explaining each step and citing exact evidence tags."
    ),
    "DIRECT": (
        "Direct-answer override mode requested by the learner. Give a clear, concise answer "
        "directly supported by the evidence, distinguishing verbatim quotes from interpretation."
    ),
}

DEPTH_INSTRUCTIONS: dict[str, str] = {
    "CONCISE": "Keep response under ~120 words.",
    "STANDARD": "Keep response well-structured and around 150–260 words.",
    "DEEP": "Provide a thorough, well-structured explanation with nuances and limitations.",
}


class TutorGraphState(TypedDict):
    question: str
    mode: str
    depth: str
    direct_answer_override: bool
    retrieved_segments: list[RetrievedSegment]
    evidence_block: str
    response_text: str
    response_type: str
    citations: list[dict[str, Any]]
    invalid_tags: list[str]
    evidence_status: str
    next_action: str
    llm_response: LLMResponse | None


def _assemble_context_node(state: TutorGraphState) -> dict[str, Any]:
    tagged = [
        (seg.tag, f"{seg.source_title}, {seg.location_label}", seg.content)
        for seg in state["retrieved_segments"]
    ]
    return {"evidence_block": wrap_untrusted_evidence(tagged)}


async def _generate_reply_node(state: TutorGraphState, config: RunnableConfig) -> dict[str, Any]:
    effective_mode = "DIRECT" if state["direct_answer_override"] else state["mode"]
    segments = state["retrieved_segments"]

    # Abstain when zero authorized evidence segments match (KIV-EVD-002 / AT-11)
    if not segments:
        return {
            "response_text": (
                "I do not have enough evidence in your selected workspace sources to answer this "
                "question reliably. Try uploading relevant lecture notes/PDFs or widening your "
                "source scope in the Knowledge Vault."
            ),
            "response_type": "ABSTENTION",
            "next_action": "ADD_SOURCES",
            "llm_response": None,
        }

    # Honest fallback when no live LLM provider (Groq/OpenRouter) is configured yet
    if not has_live_ai_provider():
        top = segments[0]
        preview = top.content[:320].strip()
        return {
            "response_text": (
                f"Live AI generation is awaiting provider credentials (`GROQ_API_KEY` or `OPENROUTER_API_KEY`). "
                f"However, I retrieved the most relevant source passage directly from your "
                f"Knowledge Vault [{top.tag}]:\n\n> \"{preview}\"\n\n"
                f"Configure `GROQ_API_KEY` or `OPENROUTER_API_KEY` in your local `.env.local` to enable full guided tutoring."
            ),
            "response_type": "EVIDENCE_EXCERPT",
            "next_action": "CONFIGURE_AI_PROVIDER",
            "llm_response": None,
        }

    system_prompt = (
        "You are Kivo Learn, an evidence-first academic tutor.\n"
        f"{MODE_INSTRUCTIONS.get(effective_mode, MODE_INSTRUCTIONS['TUTOR'])}\n"
        f"{DEPTH_INSTRUCTIONS.get(state['depth'], DEPTH_INSTRUCTIONS['STANDARD'])}\n"
        "Clearly separate direct quotes from your explanation. Never fabricate citations."
    )
    user_prompt = (
        f"Learner question:\n{state['question']}\n\n"
        f"Authorized source evidence:\n{state['evidence_block']}\n\n"
        "Respond strictly grounded in the evidence above and cite tags like [S1]."
    )

    cfg_meta = dict((config or {}).get("metadata") or {})
    llm_resp = await safe_llm_call(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        task_type="tutor_turn",
        run_name="kivo.learn.tutor_llm",
        tags=[f"mode:{effective_mode}", f"depth:{state['depth']}"],
        metadata={
            "effective_mode": effective_mode,
            "depth": state["depth"],
            "evidence_segment_count": len(segments),
            "workspace_hash": cfg_meta.get("workspace_hash"),
        },
    )
    if llm_resp is None:
        return {
            "response_text": "The AI provider is temporarily unavailable. Please retry in a moment.",
            "response_type": "ERROR",
            "next_action": "RETRY",
            "llm_response": None,
        }

    next_action = "WAIT_FOR_ATTEMPT" if effective_mode == "TUTOR" else "CONTINUE_LEARNING"
    resp_type = "GUIDED_QUESTION" if effective_mode == "TUTOR" else "EXPLANATION"
    return {
        "response_text": llm_resp.text,
        "response_type": resp_type,
        "next_action": next_action,
        "llm_response": llm_resp,
    }


def _verify_citations_node(state: TutorGraphState) -> dict[str, Any]:
    if state["response_type"] == "ABSTENTION":
        return {"citations": [], "invalid_tags": [], "evidence_status": "UNVERIFIED"}

    resolved: list[ResolvedCitation]
    resolved, invalid_tags, evidence_status = resolve_citations(
        generated_text=state["response_text"],
        retrieved_segments=state["retrieved_segments"],
    )
    return {
        "citations": [c.to_dict() for c in resolved],
        "invalid_tags": invalid_tags,
        "evidence_status": evidence_status,
    }


def _build_tutor_graph() -> Any:
    workflow = StateGraph(TutorGraphState)
    workflow.add_node("assemble_context", _assemble_context_node)
    workflow.add_node("generate_reply", _generate_reply_node)
    workflow.add_node("verify_citations", _verify_citations_node)

    workflow.set_entry_point("assemble_context")
    workflow.add_edge("assemble_context", "generate_reply")
    workflow.add_edge("generate_reply", "verify_citations")
    workflow.add_edge("verify_citations", END)
    return workflow.compile()


tutor_graph = _build_tutor_graph()
