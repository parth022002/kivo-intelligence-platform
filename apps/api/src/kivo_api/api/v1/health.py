from fastapi import APIRouter
from sqlalchemy import text

from kivo_api.core.config import settings
from kivo_api.core.database import engine
from kivo_api.modules.ai.gateway import has_live_ai_provider
from kivo_api.modules.ai.observability import langsmith_status_summary

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "kivo-api",
        "env": settings.app_env,
        "auth_mode": settings.auth_mode,
        "ai_provider": settings.ai_provider_default,
        "ai_configured": has_live_ai_provider(),
        "langsmith": langsmith_status_summary(),
        "auth_configured": (
            True
            if settings.auth_mode.lower() == "poc"
            else bool(settings.clerk_jwks_url and settings.clerk_issuer)
        ),
    }


@router.get("/health/ready")
async def readiness() -> dict[str, object]:
    db_ok = False
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    redis_status = "not_configured"
    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        try:
            import httpx

            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{settings.upstash_redis_rest_url.rstrip('/')}/ping",
                    headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
                )
            redis_status = "up" if resp.status_code == 200 else "down"
        except Exception:
            redis_status = "down"

    return {
        "status": "ready" if db_ok else "degraded",
        "database": "up" if db_ok else "down",
        "redis": redis_status,
        "ocr_enabled": settings.ocr_enabled,
        "max_upload_bytes": settings.max_upload_bytes,
    }
