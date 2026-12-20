"""HMAC-SHA256 signed job dispatch & verification (KSS-014, ADR-0005)."""

import hashlib
import hmac
import json
import time
from typing import Any

from kivo_api.core.config import settings


def sign_job_payload(payload: dict[str, Any], *, secret: str | None = None) -> dict[str, Any]:
    key = (secret or settings.job_signing_secret).encode("utf-8")
    issued_at = int(time.time())
    envelope = {
        "payload": payload,
        "issued_at": issued_at,
    }
    canonical = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
    signature = hmac.new(key, canonical, hashlib.sha256).hexdigest()
    return {**envelope, "signature": signature}


def verify_job_payload(
    signed_envelope: dict[str, Any],
    *,
    secret: str | None = None,
    max_age_seconds: int = 3600,
) -> dict[str, Any]:
    sig = signed_envelope.get("signature")
    issued_at = signed_envelope.get("issued_at")
    payload = signed_envelope.get("payload")
    if not isinstance(sig, str) or not isinstance(issued_at, int) or not isinstance(payload, dict):
        raise ValueError("Malformed signed job envelope.")

    if abs(int(time.time()) - issued_at) > max_age_seconds:
        raise ValueError("Signed job envelope has expired.")

    key = (secret or settings.job_signing_secret).encode("utf-8")
    canonical = json.dumps(
        {"payload": payload, "issued_at": issued_at}, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    expected = hmac.new(key, canonical, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        raise ValueError("Invalid job payload signature.")
    return payload
