"""Tests for public contact / suggestion / bug-report endpoint."""

from __future__ import annotations

from conftest import make_jwt


async def test_contact_submit_and_list(client) -> None:
    http, rsa_key, _ = client
    hdr = {"Authorization": f"Bearer {make_jwt(rsa_key, sub='contact_tester')}"}

    r_post = await http.post(
        "/api/v1/contact",
        json={
            "name": "Rohan Verma",
            "email": "rohan@example.com",
            "category": "suggestion",
            "subject": "Add dark mode toggle shortcut",
            "message": "Love KIVO! Please add a keyboard shortcut to toggle themes.",
        },
        headers=hdr,
    )
    assert r_post.status_code == 201
    assert "Parth Ahuja" in r_post.json()["message"]

    r_get = await http.get("/api/v1/contact", headers=hdr)
    assert r_get.status_code == 200
    items = r_get.json()["items"]
    assert len(items) == 1
    assert items[0]["subject"] == "Add dark mode toggle shortcut"
    assert items[0]["category"] == "suggestion"

    r_bad = await http.post(
        "/api/v1/contact",
        json={"name": "A", "email": "x", "category": "invalid", "subject": "hi", "message": "short"},
        headers=hdr,
    )
    assert r_bad.status_code == 422
