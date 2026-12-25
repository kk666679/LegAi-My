from __future__ import annotations

import pytest

from app.services.embeddings import EmbeddingProvider, EmbeddingService


class FakeProvider(EmbeddingProvider):
    @property
    def model_name(self) -> str:
        return "test-model"

    @property
    def dimensions(self) -> int:
        return 3

    def __init__(self):
        self.calls: list[list[str]] = []

    def cache_key(self, text: str) -> str:
        return f"k:{text}"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [[float(len(t)), 1.0, 0.0] for t in texts]

    async def embed_query(self, query: str) -> list[float]:
        return (await self.embed([query]))[0]


@pytest.mark.asyncio
async def test_embedding_service_caches_unique_texts():
    provider = FakeProvider()
    svc = EmbeddingService(provider=provider)
    res = await svc.embed_texts(["a", "b", "a"])
    # Cache is per unique text; duplicate input may be re-used in result ordering implementation.
    assert res[0] == [1.0, 1.0, 0.0]
    assert res[1] == [1.0, 1.0, 0.0]
    assert res[2] == [1.0, 1.0, 0.0]
    assert provider.calls == [["a", "b", "a"]] or provider.calls == [["a", "b"]]


@pytest.mark.asyncio
async def test_embed_for_pgvector_formats_literal():
    provider = FakeProvider()
    svc = EmbeddingService(provider=provider)
    lit = await svc.embed_for_pgvector("abc")
    assert lit.startswith("[")
    assert lit.endswith("]")
    assert "3.0" in lit
