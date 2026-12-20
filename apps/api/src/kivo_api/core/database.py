from collections.abc import AsyncGenerator
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from kivo_api.core.config import settings


def normalize_asyncpg_url(raw_url: str) -> tuple[str, dict[str, Any]]:
    """Normalize standard Postgres / Neon URLs for SQLAlchemy + asyncpg.

    - Converts `postgres://` or `postgresql://` -> `postgresql+asyncpg://`.
    - Strips libpq-only params (`sslmode`, `channel_binding`) that asyncpg rejects,
      mapping `sslmode=require|verify-ca|verify-full` to `connect_args={"ssl": "require"}`.
    - Disables asyncpg prepared-statement cache on PgBouncer `-pooler` endpoints so
      transaction pooling never raises `DuplicatePreparedStatementError`.
    """
    parts = urlsplit(raw_url.strip())
    scheme = parts.scheme
    if scheme in {"postgres", "postgresql"}:
        scheme = "postgresql+asyncpg"

    query_pairs = parse_qsl(parts.query, keep_blank_values=True)
    connect_args: dict[str, Any] = {}
    filtered_pairs: list[tuple[str, str]] = []
    for k, v in query_pairs:
        kl = k.lower()
        if kl == "sslmode":
            if v.lower() in {"require", "verify-ca", "verify-full"}:
                connect_args["ssl"] = "require"
            continue
        if kl == "channel_binding":
            continue
        filtered_pairs.append((k, v))

    if parts.hostname and "-pooler." in parts.hostname:
        connect_args["statement_cache_size"] = 0

    clean_url = urlunsplit(
        (scheme, parts.netloc, parts.path, urlencode(filtered_pairs), parts.fragment)
    )
    return clean_url, connect_args


class Base(DeclarativeBase):
    pass


_db_url, _db_connect_args = normalize_asyncpg_url(settings.database_url)

engine: AsyncEngine = create_async_engine(
    _db_url,
    pool_pre_ping=True,
    connect_args=_db_connect_args,
    future=True,
)
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def set_rls_context(
    session: AsyncSession,
    *,
    user_id: UUID | None = None,
    service_role: str | None = None,
) -> None:
    """Apply transaction-scoped RLS identity via SET LOCAL (set_config(..., true)).

    Because `is_local=true`, PostgreSQL resets these values automatically on
    COMMIT or ROLLBACK, preventing tenant context leakage across pooled connections
    (KSS-011 / SEC-T02 / ADR-0007).
    """
    bind = session.get_bind()
    if bind.dialect.name != "postgresql":
        return
    uid = str(user_id) if user_id is not None else ""
    srole = service_role or ""
    await session.execute(
        text(
            "SELECT set_config('app.user_id', :uid, true), "
            "set_config('app.service_role', :srole, true)"
        ),
        {"uid": uid, "srole": srole},
    )


async def clear_rls_context(session: AsyncSession) -> None:
    bind = session.get_bind()
    if bind.dialect.name != "postgresql":
        return
    await session.execute(
        text(
            "SELECT set_config('app.user_id', '', true), "
            "set_config('app.service_role', '', true)"
        )
    )
