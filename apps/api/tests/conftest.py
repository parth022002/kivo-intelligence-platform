"""Shared pytest fixtures: isolated async SQLite DB, real RS256 JWKS keypair, in-memory storage."""

from __future__ import annotations

import json
import time
from collections.abc import AsyncGenerator
from typing import Any

import jwt
import pytest
import pytest_asyncio
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import kivo_api.models  # noqa: F401
from kivo_api.core.config import settings
from kivo_api.core.database import Base, get_db
from kivo_api.core.security import get_jwks_cache
from kivo_api.core.storage import ObjectMetadata, set_storage_override
from kivo_api.main import app

TEST_ISSUER = "https://clerk.test.kivo.local"
TEST_KID = "kivo-test-key-1"


class InMemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}

    def generate_upload_url(
        self, *, object_key: str, content_type: str, expires_in: int | None = None
    ) -> str:
        return f"https://storage.local/upload/{object_key}?ttl={expires_in or 300}"

    def generate_download_url(
        self, *, object_key: str, filename: str | None = None, expires_in: int | None = None
    ) -> str:
        return f"https://storage.local/download/{object_key}?ttl={expires_in or 300}"

    def head_object(self, *, object_key: str) -> ObjectMetadata | None:
        item = self.objects.get(object_key)
        if item is None:
            return None
        data, ctype = item
        return ObjectMetadata(size_bytes=len(data), content_type=ctype, etag="test-etag")

    def get_object_bytes(self, *, object_key: str) -> bytes:
        return self.objects[object_key][0]

    def put_object_bytes(self, *, object_key: str, data: bytes, content_type: str) -> str:
        import hashlib

        self.objects[object_key] = (data, content_type)
        return hashlib.sha256(data).hexdigest()

    def delete_object(self, *, object_key: str) -> None:
        self.objects.pop(object_key, None)


@pytest.fixture(scope="session")
def rsa_keypair() -> tuple[Any, dict[str, Any]]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk["kid"] = TEST_KID
    public_jwk["use"] = "sig"
    public_jwk["alg"] = "RS256"
    return private_key, {"keys": [public_jwk]}


def make_jwt(
    private_key: Any,
    *,
    sub: str,
    email: str | None = None,
    name: str | None = None,
    iss: str = TEST_ISSUER,
    exp_offset: int = 3600,
    azp: str | None = "http://localhost:3000",
) -> str:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": sub,
        "iss": iss,
        "iat": now,
        "exp": now + exp_offset,
    }
    if email:
        payload["email"] = email
    if name:
        payload["name"] = name
    if azp:
        payload["azp"] = azp
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": TEST_KID})


@pytest_asyncio.fixture
async def db_session(tmp_path) -> AsyncGenerator[AsyncSession, None]:
    db_file = tmp_path / "test_kivo.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def client(
    db_session: AsyncSession, rsa_keypair: tuple[Any, dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[tuple[AsyncClient, Any, InMemoryStorage], None]:
    private_key, jwks = rsa_keypair
    monkeypatch.setattr(settings, "auth_mode", "clerk")
    monkeypatch.setattr(settings, "clerk_jwks_url", f"{TEST_ISSUER}/.well-known/jwks.json")
    monkeypatch.setattr(settings, "clerk_issuer", TEST_ISSUER)
    monkeypatch.setattr(settings, "clerk_authorized_parties", "http://localhost:3000")
    get_jwks_cache().set_static_keys(jwks)

    mem_storage = InMemoryStorage()
    set_storage_override(mem_storage)

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, private_key, mem_storage

    app.dependency_overrides.clear()
    set_storage_override(None)
