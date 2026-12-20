"""Lightweight sliding-window rate limiter (Upstash Redis REST + in-memory fallback).

Protects AI and Agentic RAG endpoints against burst abuse while degrading gracefully
in single-process local development when Redis credentials are absent.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

import httpx
from fastapi import status

from kivo_api.core.config import settings
from kivo_api.core.errors import KivoError

_local_buckets: dict[str, deque[float]] = defaultdict(deque)


async def enforce_rate_limit(
    *,
    key: str,
    limit: int,
    window_seconds: int = 60,
) -> None:
    """Enforce a per-key sliding/fixed window limit; raises 429 on breach."""
    # Prefer Upstash Redis REST in production when configured
    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        bucket = int(time.time() // window_seconds)
        redis_key = f"kivo:rl:{key}:{bucket}"
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        try:
            async with httpx.AsyncClient(timeout=2.5) as client:
                r = await client.post(
                    f"{base}/pipeline",
                    headers=headers,
                    json=[["INCR", redis_key], ["EXPIRE", redis_key, window_seconds]],
                )
            if r.status_code == 200:
                count = int(r.json()[0]["result"])
                if count > limit:
                    raise KivoError(
                        "RATE_LIMITED",
                        f"Rate limit exceeded ({limit} requests per {window_seconds}s). Please retry shortly.",
                        status.HTTP_429_TOO_MANY_REQUESTS,
                        retryable=True,
                    )
                return
        except KivoError:
            raise
        except Exception:
            # Fail over cleanly to process-local limiter if Redis briefly hiccups
            pass

    now = time.monotonic()
    cutoff = now - window_seconds
    dq = _local_buckets[key]
    while dq and dq[0] < cutoff:
        dq.popleft()
    if len(dq) >= limit:
        raise KivoError(
            "RATE_LIMITED",
            f"Rate limit exceeded ({limit} requests per {window_seconds}s). Please retry shortly.",
            status.HTTP_429_TOO_MANY_REQUESTS,
            retryable=True,
        )
    dq.append(now)
