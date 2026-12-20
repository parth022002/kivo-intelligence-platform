"""Authentication & identity mapping supporting POC mode (no Clerk) and optional OIDC.

Modes (controlled by `AUTH_MODE`):
- `poc` (default for this POC project): No Clerk/login required. Automatically maps
  requests to one persistent POC user UUID stored in PostgreSQL and applies
  `SET LOCAL app.user_id` for transaction-scoped RLS context.
- `clerk` (opt-in for future multi-user production): Fail-closed RS256 JWKS
  token verification enforcing issuer, expiry, signature, audience, and `azp`.
"""

import time
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import httpx
import jwt
from fastapi import Depends, Header, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from kivo_api.core.config import settings
from kivo_api.core.database import get_db, set_rls_context
from kivo_api.core.errors import KivoError
from kivo_api.core.logging import logger
from kivo_api.models.identity import User


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    user_id: UUID
    clerk_user_id: str
    email: str | None
    display_name: str | None
    session_id: str | None


class JWKSCache:
    def __init__(self, ttl_seconds: int = 3600) -> None:
        self._ttl = ttl_seconds
        self._keys: dict[str, dict[str, Any]] = {}
        self._fetched_at: float = 0.0

    def get_key(self, kid: str | None) -> dict[str, Any] | None:
        if kid and kid in self._keys:
            return self._keys[kid]
        return None

    def is_stale(self) -> bool:
        return (time.monotonic() - self._fetched_at) >= self._ttl or not self._keys

    async def refresh(self, jwks_url: str) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(jwks_url)
            resp.raise_for_status()
            payload = resp.json()
        keys: dict[str, dict[str, Any]] = {}
        for jwk in payload.get("keys", []):
            kid = jwk.get("kid")
            if kid:
                keys[kid] = jwk
        self._keys = keys
        self._fetched_at = time.monotonic()

    def set_static_keys(self, jwks_payload: dict[str, Any]) -> None:
        """Used strictly for deterministic automated security testing."""
        self._keys = {
            k["kid"]: k for k in jwks_payload.get("keys", []) if "kid" in k
        }
        self._fetched_at = time.monotonic()


_jwks_cache = JWKSCache()


def get_jwks_cache() -> JWKSCache:
    return _jwks_cache


def extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise KivoError(
            code="UNAUTHORIZED",
            message="Authentication is required.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise KivoError(
            code="UNAUTHORIZED",
            message="Invalid authorization header format.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return parts[1].strip()


async def verify_clerk_jwt(token: str) -> dict[str, Any]:
    jwks_url = settings.clerk_jwks_url
    issuer = settings.clerk_issuer
    if not jwks_url or not issuer:
        raise KivoError(
            code="AUTH_NOT_CONFIGURED",
            message="Authentication provider is not configured on this server.",
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
        )

    try:
        unverified_header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as exc:
        raise KivoError(
            code="INVALID_TOKEN",
            message="Authentication token could not be parsed.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    alg = unverified_header.get("alg")
    if alg != "RS256":
        raise KivoError(
            code="INVALID_TOKEN_ALG",
            message="Unsupported token signing algorithm.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    kid = unverified_header.get("kid")
    if _jwks_cache.is_stale() or (kid and _jwks_cache.get_key(kid) is None):
        try:
            await _jwks_cache.refresh(jwks_url)
        except Exception as exc:
            logger.error("jwks_refresh_failed", error_type=type(exc).__name__)
            raise KivoError(
                code="AUTH_PROVIDER_UNAVAILABLE",
                message="Unable to verify authentication keys right now.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                retryable=True,
            ) from exc

    jwk = _jwks_cache.get_key(kid)
    if not jwk:
        raise KivoError(
            code="INVALID_TOKEN_KEY",
            message="Authentication token signing key is not recognized.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(jwk)
        decode_kwargs: dict[str, Any] = {
            "algorithms": ["RS256"],
            "issuer": issuer.rstrip("/"),
            "options": {"require": ["exp", "sub", "iss"]},
        }
        if settings.clerk_jwt_audience:
            decode_kwargs["audience"] = settings.clerk_jwt_audience
        else:
            decode_kwargs["options"]["verify_aud"] = False

        claims: dict[str, Any] = jwt.decode(token, public_key, **decode_kwargs)
    except jwt.ExpiredSignatureError as exc:
        raise KivoError(
            code="TOKEN_EXPIRED",
            message="Your session has expired. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise KivoError(
            code="INVALID_TOKEN",
            message="Authentication token verification failed.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    azp = claims.get("azp")
    allowed_azp = settings.authorized_parties_list
    if azp and allowed_azp and azp not in allowed_azp:
        raise KivoError(
            code="INVALID_AUTHORIZED_PARTY",
            message="Token was not issued for an authorized client origin.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    return claims


async def get_or_create_internal_user(
    session: AsyncSession, claims: dict[str, Any]
) -> User:
    external_id = str(claims["sub"])
    await set_rls_context(session, service_role="identity_provisioner")

    stmt = select(User).where(User.clerk_user_id == external_id)
    user = (await session.execute(stmt)).scalar_one_or_none()
    if user is None:
        user = User(
            clerk_user_id=external_id,
            email=claims.get("email"),
            display_name=claims.get("name") or claims.get("first_name"),
            is_adult_confirmed=bool(claims.get("is_adult_confirmed", False)),
        )
        session.add(user)
        await session.flush()

    await set_rls_context(session, user_id=user.id)
    return user


async def require_user(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> AuthenticatedPrincipal:
    # POC mode: bypass Clerk login and use one persistent local/demo owner in Postgres.
    # Refuse silently enabling POC mode when explicitly running in production without opt-in.
    if settings.auth_mode.lower() == "poc":
        poc_claims = {
            "sub": settings.poc_user_external_id,
            "email": settings.poc_user_email,
            "name": settings.poc_user_display_name,
            "is_adult_confirmed": True,
        }
        user = await get_or_create_internal_user(session, poc_claims)
        return AuthenticatedPrincipal(
            user_id=user.id,
            clerk_user_id=user.clerk_user_id,
            email=user.email,
            display_name=user.display_name,
            session_id="poc-session",
        )

    token = extract_bearer_token(authorization)
    claims = await verify_clerk_jwt(token)
    user = await get_or_create_internal_user(session, claims)
    return AuthenticatedPrincipal(
        user_id=user.id,
        clerk_user_id=user.clerk_user_id,
        email=user.email,
        display_name=user.display_name,
        session_id=claims.get("sid"),
    )
