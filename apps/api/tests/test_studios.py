"""Tests for Kivo Research, Insight, and Case Studios."""

from __future__ import annotations

import json

import pymupdf as fitz
from conftest import make_jwt

from kivo_api.modules.ai.gateway import LLMResponse, set_llm_provider_override


class StudioFakeLLM:
    def __init__(self, reply: str) -> None:
        self._reply = reply

    async def generate(self, *, system_prompt, user_prompt, model_id=None, temperature=0.2):
        return LLMResponse(
            text=self._reply,
            provider="fake",
            model_id="fake-studio-1",
            input_tokens=40,
            output_tokens=60,
            latency_ms=12,
        )


def _auth(rsa_key, sub: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_jwt(rsa_key, sub=sub)}"}


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


async def test_research_studio_synthesis_and_isolation(client) -> None:
    http, rsa_key, _ = client
    h_owner = _auth(rsa_key, "user_research_owner")
    h_other = _auth(rsa_key, "user_research_other")

    ws_id = (await http.post("/api/v1/workspaces", json={"name": "Research WS"}, headers=h_owner)).json()["id"]

    # Empty workspace -> honest abstention
    r_empty = await http.post(
        "/api/v1/studios/research/synthesize",
        json={
            "workspace_id": ws_id,
            "title": "No Sources Brief",
            "question": "What does empirical data say about WACC?",
        },
        headers=h_owner,
    )
    assert r_empty.status_code == 201
    assert r_empty.json()["metadata"]["evidence_status"] == "UNVERIFIED"

    # Upload real PDF
    pdf = _make_pdf(
        "Empirical corporate finance studies find WACC increases with debt-to-equity risk [note A]."
    )
    r_up = await http.post(
        "/api/v1/sources/direct-upload",
        data={"workspace_id": ws_id, "title": "WACC Study", "rights_confirmation": "true"},
        files={"file": ("wacc.pdf", pdf, "application/pdf")},
        headers=h_owner,
    )
    assert r_up.status_code == 201

    fake_json = json.dumps(
        {
            "summary": "Evidence indicates WACC rises with leverage risk [S1] and not [S99].",
            "agreement": ["Higher leverage increases weighted capital cost [S1]."],
            "contradictions": [],
            "evidence_gaps": ["Limited emerging-market sample."],
            "matrix_rows": [
                {"source_tag": "S1", "finding": "WACC rises with leverage", "caveat": "Single study"},
                {"source_tag": "S99", "finding": "Fake source", "caveat": "Should be dropped"},
            ],
        }
    )
    set_llm_provider_override(StudioFakeLLM(fake_json))
    try:
        r_syn = await http.post(
            "/api/v1/studios/research/synthesize",
            json={
                "workspace_id": ws_id,
                "title": "WACC Brief",
                "question": "How does leverage affect WACC?",
            },
            headers=h_owner,
        )
        assert r_syn.status_code == 201
        body = r_syn.json()
        assert body["metadata"]["evidence_status"] == "PARTIALLY_SUPPORTED"
        assert "S99" in body["metadata"]["invalid_citation_tags_stripped"]
        assert len(body["metadata"]["matrix_rows"]) == 1
        assert body["metadata"]["matrix_rows"][0]["source_tag"] == "S1"
        brief_id = body["id"]
    finally:
        set_llm_provider_override(None)

    # Cross-tenant denied
    r_idor = await http.get(f"/api/v1/studios/research/briefs?workspace_id={ws_id}", headers=h_other)
    assert r_idor.status_code == 404

    r_del = await http.delete(f"/api/v1/studios/research/briefs/{brief_id}", headers=h_owner)
    assert r_del.status_code == 200


async def test_insight_studio_csv_profiler(client) -> None:
    http, rsa_key, _ = client
    h_owner = _auth(rsa_key, "user_insight_owner")
    ws_id = (await http.post("/api/v1/workspaces", json={"name": "Insight WS"}, headers=h_owner)).json()["id"]

    csv_data = (
        b"region,revenue,date\n"
        b"North,100,2026-01-01\n"
        b"North,100,2026-01-01\n"
        b"South,120,2026-01-02\n"
        b"East,,2026-01-03\n"
    )

    r_csv = await http.post(
        "/api/v1/studios/insight/analyze",
        data={"workspace_id": ws_id, "title": "Regional Sales"},
        files={"file": ("sales.csv", csv_data, "text/csv")},
        headers=h_owner,
    )
    assert r_csv.status_code == 201
    meta = r_csv.json()["metadata"]
    assert meta["row_count"] == 4
    assert meta["column_count"] == 3
    assert meta["duplicate_rows"] == 1
    assert meta["missing_pct"] == 8.3
    rev_col = next(c for c in meta["columns"] if c["name"] == "revenue")
    assert rev_col["type"] == "numeric"
    assert rev_col["min"] == 100.0
    assert rev_col["max"] == 120.0
    assert rev_col["missing_count"] == 1

    # Reject non-CSV
    r_bad = await http.post(
        "/api/v1/studios/insight/analyze",
        data={"workspace_id": ws_id, "title": "Bad"},
        files={"file": ("bad.xlsx", b"abc", "application/octet-stream")},
        headers=h_owner,
    )
    assert r_bad.status_code == 400


async def test_case_studio_deterministic_scenarios(client) -> None:
    http, rsa_key, _ = client
    h_owner = _auth(rsa_key, "user_case_owner")
    ws_id = (await http.post("/api/v1/workspaces", json={"name": "Case WS"}, headers=h_owner)).json()["id"]

    fake_json = json.dumps(
        {
            "issue_tree": ["Demand elasticity", "Customer acquisition cost"],
            "framework_rationale": "Unit economics isolates break-even risk.",
            "blind_spots": ["Competitor pricing response"],
            "tradeoffs": ["Speed vs margin"],
            "recommendation": "Pilot base scenario before full rollout.",
        }
    )
    set_llm_provider_override(StudioFakeLLM(fake_json))
    try:
        r_case = await http.post(
            "/api/v1/studios/case/analyze",
            json={
                "workspace_id": ws_id,
                "title": "Expansion Case",
                "problem_statement": "Should we expand into Tier-2 cities this year?",
                "unit_label": "INR",
                "assumptions": ["CAC stays stable"],
                "scenarios": [
                    {"name": "Best", "revenue": 200, "cost": 100, "probability": 0.25},
                    {"name": "Base", "revenue": 120, "cost": 80, "probability": 0.50},
                    {"name": "Worst", "revenue": 60, "cost": 80, "probability": 0.25},
                ],
            },
            headers=h_owner,
        )
        assert r_case.status_code == 201
        meta = r_case.json()["metadata"]
        # Expected value = 0.25*100 + 0.50*40 + 0.25*(-20) = 25 + 20 - 5 = 40.0
        assert meta["expected_value"] == 40.0
        assert meta["scenarios"][0]["margin_pct"] == 50.0
        assert meta["scenarios"][2]["net_value"] == -20.0
        assert meta["issue_tree"] == ["Demand elasticity", "Customer acquisition cost"]
        assert meta["assumptions"] == ["CAC stays stable"]
    finally:
        set_llm_provider_override(None)
