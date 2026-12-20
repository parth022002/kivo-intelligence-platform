"""Security tests: RS256 Clerk JWT verification, IDOR & cross-tenant isolation (SEC-T01)."""

from __future__ import annotations

import pytest
from conftest import make_jwt


@pytest.mark.asyncio
async def test_unauthenticated_request_denied(client) -> None:
    ac, _key, _storage = client
    res = await ac.get("/api/v1/workspaces")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_expired_and_wrong_azp_tokens_rejected(client) -> None:
    ac, key, _storage = client

    expired = make_jwt(key, sub="user_exp", exp_offset=-60)
    r1 = await ac.get("/api/v1/workspaces", headers={"Authorization": f"Bearer {expired}"})
    assert r1.status_code == 401
    assert r1.json()["error"]["code"] == "TOKEN_EXPIRED"

    bad_azp = make_jwt(key, sub="user_azp", azp="https://evil.example.com")
    r2 = await ac.get("/api/v1/workspaces", headers={"Authorization": f"Bearer {bad_azp}"})
    assert r2.status_code == 401
    assert r2.json()["error"]["code"] == "INVALID_AUTHORIZED_PARTY"


@pytest.mark.asyncio
async def test_cross_tenant_idor_denied(client) -> None:
    ac, key, _storage = client
    tok_a = make_jwt(key, sub="clerk_user_a", email="a@example.com", name="Alice")
    tok_b = make_jwt(key, sub="clerk_user_b", email="b@example.com", name="Bob")
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    # Alice creates workspace & subject
    ws_res = await ac.post("/api/v1/workspaces", json={"name": "Alice Finance"}, headers=hdr_a)
    assert ws_res.status_code == 201
    ws_id = ws_res.json()["id"]

    subj_res = await ac.post(
        "/api/v1/subjects",
        json={"workspace_id": ws_id, "title": "Corporate Finance"},
        headers=hdr_a,
    )
    assert subj_res.status_code == 201
    subj_id = subj_res.json()["id"]

    # Bob lists workspaces -> Alice's workspace must NOT appear
    bob_list = await ac.get("/api/v1/workspaces", headers=hdr_b)
    assert bob_list.status_code == 200
    assert bob_list.json()["items"] == []

    # Bob tries IDOR read, patch, delete, subject read, and vault search
    assert (await ac.get(f"/api/v1/workspaces/{ws_id}", headers=hdr_b)).status_code == 404
    assert (
        await ac.patch(f"/api/v1/workspaces/{ws_id}", json={"name": "Hacked"}, headers=hdr_b)
    ).status_code == 404
    assert (await ac.delete(f"/api/v1/workspaces/{ws_id}", headers=hdr_b)).status_code == 404
    assert (await ac.get(f"/api/v1/subjects/{subj_id}", headers=hdr_b)).status_code == 404
    assert (
        await ac.post(
            "/api/v1/vault/search",
            json={"workspace_id": ws_id, "query": "finance"},
            headers=hdr_b,
        )
    ).status_code == 404


@pytest.mark.asyncio
async def test_poc_mode_auto_provisions_without_token(client, monkeypatch) -> None:
    from kivo_api.core.config import settings

    ac, _key, _storage = client
    monkeypatch.setattr(settings, "auth_mode", "poc")

    # Health reports POC mode
    h = await ac.get("/api/v1/health")
    assert h.status_code == 200
    assert h.json()["auth_mode"] == "poc"
    assert h.json()["auth_configured"] is True

    # Workspace create & list work with NO Authorization header
    created = await ac.post("/api/v1/workspaces", json={"name": "POC Finance Workspace"})
    assert created.status_code == 201
    ws_id = created.json()["id"]

    listed = await ac.get("/api/v1/workspaces")
    assert listed.status_code == 200
    assert any(item["id"] == ws_id for item in listed.json()["items"])
