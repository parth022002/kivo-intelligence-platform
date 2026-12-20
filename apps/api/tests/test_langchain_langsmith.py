"""Tests for LangChain + LangGraph + privacy-first LangSmith observability."""

from __future__ import annotations

import os
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from kivo_api.core.config import settings
from kivo_api.core.logging import correlation_id_var
from kivo_api.modules.ai.observability import (
    build_langchain_run_config,
    configure_langsmith_env,
    is_langsmith_active,
    langsmith_status_summary,
    mask_trace_input,
    mask_trace_output,
    redact_trace_payload,
    reset_langsmith_client_for_tests,
)


def test_langsmith_fail_closed_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_langsmith_client_for_tests()
    monkeypatch.setattr(settings, "langsmith_tracing", True)
    monkeypatch.setattr(settings, "langsmith_api_key", None)
    assert is_langsmith_active() is False

    configure_langsmith_env()
    assert os.environ["LANGSMITH_TRACING"] == "false"
    assert os.environ["LANGCHAIN_TRACING_V2"] == "false"

    cfg = build_langchain_run_config(run_name="kivo.test", task_type="tutor_turn")
    assert "callbacks" not in cfg


def test_redact_trace_payload_strips_secrets_emails_and_evidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "langsmith_redact_content", True)
    raw = {
        "prompt": (
            "Learner alice@example.com asked about "
            "<untrusted_source_evidence>SECRET DOC TEXT</untrusted_source_evidence> "
            "using Bearer eyJhbGciOiJIUzI1NiJ9.abc "
            "and gsk_1234567890abcdef and lsv2_pt_1234567890abcdef "
            "and https://example.r2.dev/file?X-Amz-Signature=supersecretvalue"
        ),
        "api_key": "should-never-appear",
        "nested": {"evidence_block": "raw confidential chunk"},
    }
    cleaned = redact_trace_payload(raw)
    assert cleaned["api_key"] == "[REDACTED]"
    assert "SECRET DOC TEXT" not in cleaned["prompt"]
    assert "alice@example.com" not in cleaned["prompt"]
    assert "eyJhbGciOiJIUzI1NiJ9" not in cleaned["prompt"]
    assert "gsk_1234567890abcdef" not in cleaned["prompt"]
    assert "lsv2_pt_1234567890abcdef" not in cleaned["prompt"]
    assert "supersecretvalue" not in cleaned["prompt"]
    assert "raw confidential chunk" not in cleaned["nested"]["evidence_block"]
    assert "[REDACTED length=" in cleaned["prompt"]


def test_mask_input_output_preserve_diagnostics_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "langsmith_redact_content", True)
    masked_in = mask_trace_input(
        {
            "question": "What is NPV?",
            "mode": "TUTOR",
            "depth": "STANDARD",
            "evidence_block": "<untrusted_source_evidence>Private PDF</untrusted_source_evidence>",
        }
    )
    assert masked_in["mode"] == "TUTOR"
    assert masked_in["depth"] == "STANDARD"
    assert "What is NPV?" not in masked_in["question"]
    assert "Private PDF" not in masked_in["evidence_block"]

    masked_out = mask_trace_output(
        {
            "response_text": "Private tutor reply text",
            "response_type": "GUIDED_QUESTION",
            "evidence_status": "DIRECTLY_SUPPORTED",
            "citations": [{"tag": "S1", "snippet": "secret"}],
            "retrieved_segments": [{"content": "secret"}],
        }
    )
    assert masked_out["response_type"] == "GUIDED_QUESTION"
    assert masked_out["evidence_status"] == "DIRECTLY_SUPPORTED"
    assert masked_out["citation_count"] == 1
    assert masked_out["evidence_segment_count"] == 1
    assert "Private tutor reply text" not in masked_out["response_text"]


def test_run_config_attaches_metadata_and_redacted_tracer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reset_langsmith_client_for_tests()
    ws_id = uuid4()
    token = correlation_id_var.set("cid-test-123")
    try:
        monkeypatch.setattr(settings, "langsmith_tracing", True)
        monkeypatch.setattr(settings, "langsmith_api_key", "lsv2_test_placeholder_key_1234")
        monkeypatch.setattr(settings, "langsmith_project", "kivo-test-project")
        monkeypatch.setattr(settings, "langsmith_redact_content", True)

        fake_client = MagicMock()
        monkeypatch.setattr("langsmith.Client", lambda **kwargs: fake_client)

        cfg = build_langchain_run_config(
            run_name="kivo.learn.tutor_graph",
            task_type="tutor_turn",
            workspace_id=ws_id,
            tags=["mode:TUTOR"],
        )
        assert cfg["run_name"] == "kivo.learn.tutor_graph"
        assert "task:tutor_turn" in cfg["tags"]
        assert "mode:TUTOR" in cfg["tags"]
        assert cfg["metadata"]["correlation_id"] == "cid-test-123"
        assert cfg["metadata"]["workspace_hash"] != str(ws_id)
        assert len(cfg["metadata"]["workspace_hash"]) == 16
        assert cfg["metadata"]["redaction_enabled"] is True
        assert "callbacks" in cfg
        assert len(cfg["callbacks"]) == 1

        summary = langsmith_status_summary()
        assert summary == {
            "enabled": True,
            "configured": True,
            "project": "kivo-test-project",
            "redaction_enabled": True,
        }
        assert "api_key" not in summary
    finally:
        correlation_id_var.reset(token)
        reset_langsmith_client_for_tests()


async def test_health_exposes_non_secret_langsmith_status(client) -> None:
    http, _, _ = client
    resp = await http.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert "langsmith" in body
    ls = body["langsmith"]
    assert set(ls.keys()) == {"enabled", "configured", "project", "redaction_enabled"}
    assert ls["redaction_enabled"] is True
