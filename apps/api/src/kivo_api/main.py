from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from kivo_api.api.v1 import (
    agent,
    contact,
    evidence,
    exports,
    health,
    learn,
    sources,
    studios,
    users,
    workspaces,
)
from kivo_api.core.config import settings
from kivo_api.core.errors import register_exception_handlers
from kivo_api.core.logging import configure_logging, correlation_id_var, logger
from kivo_api.modules.ai.observability import configure_langsmith_env

configure_logging(settings.log_level)
configure_langsmith_env()

app = FastAPI(
    title="KIVO Intelligence Platform API",
    description="Modular, workspace-isolated, evidence-first API for KIVO.",
    version="0.2.0",
    openapi_url=f"{settings.api_prefix}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID", "Idempotency-Key"],
)


@app.middleware("http")
async def request_context_and_security_headers(request: Request, call_next) -> Response:
    cid = request.headers.get("X-Request-ID") or str(uuid4())
    token = correlation_id_var.set(cid)
    try:
        response: Response = await call_next(request)
    finally:
        correlation_id_var.reset(token)

    response.headers["X-Request-ID"] = cid
    # Baseline security headers (KSS-040)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    logger.info(
        "http_request",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
    )
    return response


register_exception_handlers(app)

app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(users.router, prefix=settings.api_prefix)
app.include_router(workspaces.router, prefix=settings.api_prefix)
app.include_router(sources.router, prefix=settings.api_prefix)
app.include_router(evidence.router, prefix=settings.api_prefix)
app.include_router(learn.router, prefix=settings.api_prefix)
app.include_router(studios.router, prefix=settings.api_prefix)
app.include_router(agent.router, prefix=settings.api_prefix)
app.include_router(contact.router, prefix=settings.api_prefix)
app.include_router(exports.router, prefix=settings.api_prefix)


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "name": "KIVO Intelligence Platform API",
        "version": "0.2.0",
        "docs": "/docs",
        "health": f"{settings.api_prefix}/health",
    }
