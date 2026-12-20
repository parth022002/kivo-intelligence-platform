"""Provider-neutral embedding adapter interface.

No paid embedding API keys are configured or required in this POC:
KIVO runs lexical PostgreSQL FTS retrieval out of the box.
Tests or future local/free embedding backends can inject an implementation
via `set_embedding_provider_override(...)`.
"""

from __future__ import annotations

from typing import Protocol


class EmbeddingProviderProtocol(Protocol):
    model_name: str
    dimension: int

    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


_embedding_override: EmbeddingProviderProtocol | None = None


def set_embedding_provider_override(provider: EmbeddingProviderProtocol | None) -> None:
    global _embedding_override
    _embedding_override = provider


def get_embedding_provider() -> EmbeddingProviderProtocol | None:
    return _embedding_override
