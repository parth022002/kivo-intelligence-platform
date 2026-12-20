"""Provider-neutral embedding adapter (ADR-0002: text-embedding-3-small, 1536 dims)."""

from __future__ import annotations

from typing import Protocol

from kivo_api.core.config import settings


class EmbeddingProviderProtocol(Protocol):
    model_name: str
    dimension: int

    async def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbeddingProvider:
    def __init__(self, api_key: str, model: str, dimension: int) -> None:
        self._api_key = api_key
        self.model_name = model
        self.dimension = dimension

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        from langchain_openai import OpenAIEmbeddings

        client = OpenAIEmbeddings(api_key=self._api_key, model=self.model_name)
        vectors = await client.aembed_documents(texts)
        return vectors


_embedding_override: EmbeddingProviderProtocol | None = None


def set_embedding_provider_override(provider: EmbeddingProviderProtocol | None) -> None:
    global _embedding_override
    _embedding_override = provider


def get_embedding_provider() -> EmbeddingProviderProtocol | None:
    if _embedding_override is not None:
        return _embedding_override
    if settings.embedding_provider == "openai" and settings.openai_api_key:
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model=settings.embedding_model,
            dimension=settings.embedding_dimension,
        )
    return None
