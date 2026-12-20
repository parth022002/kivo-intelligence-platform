"""Privacy-first LangSmith observability for LangChain & LangGraph (KSS-024, SEC-T11).

Guarantees:
- Fail-closed OFF unless BOTH `LANGSMITH_TRACING=true` AND `LANGSMITH_API_KEY` are set.
- Never sends raw `<untrusted_source_evidence>`, learner prompts, emails, API keys,
  Bearer tokens, or signed URL signatures when `LANGSMITH_REDACT_CONTENT=true` (default).
- Emits structured `RunnableConfig` metadata (correlation ID, hashed workspace ID,
  task type, model/provider tags) for every LangChain and LangGraph invocation.
"""

from __future__ import annotations

import hashlib
import os
import re
from typing import Any
from uuid import UUID

from kivo_api.core.config import settings
from kivo_api.core.logging import SENSITIVE_KEYS, correlation_id_var, redact_value

_EVIDENCE_BLOCK_RE = re.compile(
    r"<untrusted_source_evidence>.*?</untrusted_source_evidence>",
    re.DOTALL | re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_API_KEY_RE = re.compile(
    r"\b(?:gsk_[A-Za-z0-9_-]{12,}|sk-or-v1-[A-Za-z0-9_-]{12,}|sk-[A-Za-z0-9_-]{16,}|lsv2_[A-Za-z0-9_-]{12,})\b"
)

_SAFE_DIAGNOSTIC_KEYS = frozenset(
    {
        "mode",
        "depth",
        "effective_mode",
        "direct_answer_override",
        "direct_override",
        "response_type",
        "evidence_status",
        "next_action",
        "invalid_tags",
        "provider",
        "model_id",
        "input_tokens",
        "output_tokens",
        "latency_ms",
        "task_type",
        "workspace_hash",
        "correlation_id",
        "evidence_segment_count",
        "retrieved_count",
        "citation_count",
        "redaction_enabled",
    }
)


def _hash_identifier(value: UUID | str | None) -> str | None:
    if value is None:
        return None
    digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()
    return digest[:16]


def redact_trace_payload(value: Any) -> Any:
    """Recursively scrub secrets, emails, signed URLs, and source evidence blocks."""
    if isinstance(value, str):
        cleaned = redact_value(value)
        cleaned = _API_KEY_RE.sub("[API_KEY_REDACTED]", cleaned)
        cleaned = _EMAIL_RE.sub("[EMAIL_REDACTED]", cleaned)
        if settings.langsmith_redact_content:
            cleaned = _EVIDENCE_BLOCK_RE.sub(
                lambda m: f"<untrusted_source_evidence>[REDACTED length={len(m.group(0))}]</untrusted_source_evidence>",
                cleaned,
            )
        return cleaned
    if isinstance(value, dict):
        result: dict[Any, Any] = {}
        for k, v in value.items():
            key_lower = str(k).lower()
            if key_lower in SENSITIVE_KEYS:
                result[k] = "[REDACTED]"
            elif key_lower in {"evidence_block", "retrieved_segments"} and settings.langsmith_redact_content:
                count = len(v) if isinstance(v, (list, tuple)) else len(str(v))
                result[k] = f"[REDACTED count_or_len={count}]"
            else:
                result[k] = redact_trace_payload(v)
        return result
    if isinstance(value, list):
        return [redact_trace_payload(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_trace_payload(item) for item in value)
    return value


def _summarize_value(value: Any) -> Any:
    if isinstance(value, str):
        return f"[REDACTED text len={len(value)}]"
    if isinstance(value, list):
        return f"[REDACTED list count={len(value)}]"
    if isinstance(value, dict):
        return {k: f"[REDACTED len={len(str(v))}]" for k, v in value.items()}
    return f"[REDACTED type={type(value).__name__}]"


def mask_trace_input(inputs: dict[str, Any]) -> dict[str, Any]:
    """Hide raw prompts and source documents while keeping safe diagnostic fields."""
    if not settings.langsmith_redact_content:
        return redact_trace_payload(inputs)
    masked: dict[str, Any] = {}
    for k, v in inputs.items():
        if k in _SAFE_DIAGNOSTIC_KEYS:
            masked[k] = redact_trace_payload(v)
        else:
            masked[k] = _summarize_value(v)
    return masked


def mask_trace_output(outputs: dict[str, Any]) -> dict[str, Any]:
    """Hide raw generated replies/excerpts while keeping citation & status signals."""
    if not settings.langsmith_redact_content:
        return redact_trace_payload(outputs)
    masked: dict[str, Any] = {}
    for k, v in outputs.items():
        if k in _SAFE_DIAGNOSTIC_KEYS:
            masked[k] = redact_trace_payload(v)
        elif k == "citations" and isinstance(v, list):
            masked["citation_count"] = len(v)
        elif k == "retrieved_segments" and isinstance(v, list):
            masked["evidence_segment_count"] = len(v)
        else:
            masked[k] = _summarize_value(v)
    return masked


def is_langsmith_active() -> bool:
    """Tracing runs strictly when explicitly enabled AND an API key is configured."""
    return bool(settings.langsmith_tracing and settings.langsmith_api_key)


def configure_langsmith_env() -> None:
    """Keep process-level tracing env vars fail-closed and aligned with settings."""
    if not is_langsmith_active():
        os.environ["LANGSMITH_TRACING"] = "false"
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        return
    # Disable implicit env auto-tracing so only our redacted explicit LangChainTracer runs.
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    if settings.langsmith_redact_content:
        os.environ["LANGSMITH_HIDE_INPUTS"] = "true"
        os.environ["LANGSMITH_HIDE_OUTPUTS"] = "true"


_langsmith_client: Any = None


def get_langsmith_client() -> Any:
    """Return a singleton privacy-redacting LangSmith Client, or None if inactive."""
    global _langsmith_client
    if not is_langsmith_active():
        return None
    if _langsmith_client is None:
        from langsmith import Client

        _langsmith_client = Client(
            api_url=settings.langsmith_endpoint,
            api_key=settings.langsmith_api_key,
            anonymizer=redact_trace_payload,
            hide_inputs=mask_trace_input if settings.langsmith_redact_content else False,
            hide_outputs=mask_trace_output if settings.langsmith_redact_content else False,
            timeout_ms=5000,
        )
    return _langsmith_client


def reset_langsmith_client_for_tests() -> None:
    global _langsmith_client
    _langsmith_client = None


def build_langchain_run_config(
    *,
    run_name: str,
    task_type: str,
    workspace_id: UUID | str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a LangChain/LangGraph RunnableConfig with safe tags, metadata, and callbacks."""
    all_tags = ["kivo", f"env:{settings.app_env}", f"task:{task_type}"]
    if tags:
        for tag in tags:
            if tag and tag not in all_tags:
                all_tags.append(tag)

    safe_meta: dict[str, Any] = {
        "task_type": task_type,
        "redaction_enabled": settings.langsmith_redact_content,
    }
    cid = correlation_id_var.get()
    if cid:
        safe_meta["correlation_id"] = cid
    ws_hash = _hash_identifier(workspace_id)
    if ws_hash:
        safe_meta["workspace_hash"] = ws_hash
    if metadata:
        safe_meta.update(redact_trace_payload(metadata))

    config: dict[str, Any] = {
        "run_name": run_name,
        "tags": all_tags,
        "metadata": safe_meta,
    }

    client = get_langsmith_client()
    if client is not None:
        from langchain_core.tracers.langchain import LangChainTracer

        config["callbacks"] = [
            LangChainTracer(
                client=client,
                project_name=settings.langsmith_project,
                tags=all_tags,
            )
        ]

    return config


def langsmith_status_summary() -> dict[str, Any]:
    """Non-secret status summary safe to expose via /api/v1/health."""
    return {
        "enabled": bool(settings.langsmith_tracing),
        "configured": is_langsmith_active(),
        "project": settings.langsmith_project,
        "redaction_enabled": bool(settings.langsmith_redact_content),
    }
