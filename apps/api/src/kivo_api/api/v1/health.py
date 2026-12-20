from fastapi import APIRouter
from sqlalchemy import text

from kivo_api.core.config import settings
from kivo_api.core.database import engine
from kivo_api.modules.ai.gateway import has_live_ai_provider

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

    return {
        "status": "ready" if db_ok else "degraded",
        "database": "up" if db_ok else "down",
        "ocr_enabled": settings.ocr_enabled,
        "max_upload_bytes": settings.max_upload_bytes,
    }
