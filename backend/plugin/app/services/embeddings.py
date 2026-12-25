from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)
settings = get_settings()


class EmbeddingProvider(ABC):
    """Abstract base for embedding providers."""

    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @property
    @abstractmethod
    def dimensions(self) -> int: ...

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    async def embed_query(self, query: str) -> list[float]: ...

    def cache_key(self, text: str) -> str:
        return hashlib.sha256(f"{self.model_name}:{text}".encode()).hexdigest()


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Ollama-based embedding provider (for bge-m3)."""

    def __init__(self, base_url: str | None = None, model: str | None = None, timeout: float | None = None, api_key: str | None = None):
        self.base_url = (base_url or settings.ollama_host).rstrip("/")
        self._model = model or settings.embedding_model
        self._dimensions = settings.embedding_dimensions
        # Keep ingestion responsive when embeddings are unavailable/slow.
        default_timeout = float(getattr(settings, "ollama_timeout_seconds", 10.0) or 10.0)
        self._timeout = min(float(timeout) if timeout is not None else default_timeout, 15.0)
        self._api_key = api_key if api_key is not None else settings.ollama_api_key

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _headers(self) -> dict[str, str]:
        if self._api_key:
            return {"Authorization": f"Bearer {self._api_key}"}
        return {}

    async def _post_embed(self, client: httpx.AsyncClient, text_input: str) -> list[float]:
        attempts = [
            ("/api/embed", {"model": self._model, "input": text_input}),
            ("/api/embeddings", {"model": self._model, "prompt": text_input}),
        ]
        last_err: Exception | None = None
        for path, payload in attempts:
            try:
                resp = await client.post(f"{self.base_url}{path}", json=payload)
                if resp.status_code >= 400:
                    last_err = RuntimeError(f"{path} {resp.status_code}: {resp.text[:200]}")
                    continue
                data = resp.json()
                emb = data.get("embedding")
                if emb is None and isinstance(data.get("embeddings"), list) and data["embeddings"]:
                    first = data["embeddings"][0]
                    emb = first if isinstance(first, list) else None
                if not isinstance(emb, list):
                    last_err = ValueError(f"Ollama embedding response missing embedding list from {path}")
                    continue
                if len(emb) != self._dimensions:
                    log.warning(
                        "embedding_dimension_mismatch",
                        expected=self._dimensions,
                        got=len(emb),
                        model=self._model,
                        path=path,
                    )
                return [float(x) for x in emb]
            except Exception as exc:
                last_err = exc
        raise RuntimeError(f"Ollama embedding failed: {last_err}")

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings: list[list[float]] = []
        async with httpx.AsyncClient(timeout=self._timeout, headers=self._headers()) as client:
            for txt in texts:
                embeddings.append(await self._post_embed(client, txt))
        return embeddings

    async def embed_query(self, query: str) -> list[float]:
        res = await self.embed([query])
        return res[0] if res else []


class PGVectorEmbeddingProvider(EmbeddingProvider):
    """Session-aware provider that uses Ollama HTTP for vectors.

    pgai's ai.embedding_ollama returns config/jsonb in this environment; direct
    vector generation is performed via Ollama HTTP for reliability.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self._delegate = OllamaEmbeddingProvider(
            base_url=settings.ollama_host,
            model=settings.embedding_model,
            api_key=settings.ollama_api_key,
        )

    @property
    def model_name(self) -> str:
        return self._delegate.model_name

    @property
    def dimensions(self) -> int:
        return self._delegate.dimensions

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return await self._delegate.embed(texts)

    async def embed_query(self, query: str) -> list[float]:
        return await self._delegate.embed_query(query)


class EmbeddingService:
    """Unified embedding service with provider abstraction and caching."""

    def __init__(self, provider: EmbeddingProvider | None = None, session: AsyncSession | None = None):
        self.provider = provider or OllamaEmbeddingProvider()
        self.session = session
        self._cache: dict[str, list[float]] = {}

    async def embed_texts(self, texts: list[str], *, use_cache: bool = True) -> list[list[float]]:
        """Embed multiple texts with caching."""
        results: list[list[float] | None] = [None] * len(texts)
        uncached: list[str] = []
        uncached_indices: list[int] = []

        for i, txt in enumerate(texts):
            key = self.provider.cache_key(txt)
            if use_cache and key in self._cache:
                results[i] = self._cache[key]
            else:
                uncached.append(txt)
                uncached_indices.append(i)

        if uncached:
            embeddings = await self.provider.embed(uncached)
            for idx, emb, txt in zip(uncached_indices, embeddings, uncached, strict=False):
                if use_cache:
                    self._cache[self.provider.cache_key(txt)] = emb
                results[idx] = emb

        return [r if r is not None else [] for r in results]

    async def embed_query(self, query: str, *, use_cache: bool = True) -> list[float]:
        """Embed a single query text."""
        key = self.provider.cache_key(query)
        if use_cache and key in self._cache:
            return self._cache[key]
        emb = await self.provider.embed_query(query)
        if use_cache:
            self._cache[key] = emb
        return emb

    async def embed_for_pgvector(self, query: str) -> str:
        """Format query embedding as pgvector literal string for SQL."""
        emb = await self.embed_query(query)
        return "[" + ",".join(str(x) for x in emb) + "]"

    def get_model_info(self) -> dict[str, Any]:
        return {
            "model": self.provider.model_name,
            "dimensions": self.provider.dimensions,
            "provider": self.provider.__class__.__name__,
        }

    async def embed_document_chunks(
        self,
        *,
        matter_id: str,
        legal_document_id: int,
        batch_size: int = 16,
    ) -> dict[str, Any]:
        """Generate and persist embeddings for all chunks in a legal document.

        Requires DB session. Uses raw SQL updates for pgvector compatibility.
        """
        if self.session is None:
            raise RuntimeError("embed_document_chunks requires a DB session")

        try:
            probe = await self.embed_query("embedding readiness probe")
            if not probe or len(probe) != self.provider.dimensions:
                return {
                    "ok": False,
                    "embedded": 0,
                    "total": 0,
                    "model": self.provider.model_name,
                    "dimensions": self.provider.dimensions,
                    "errors": ["Embedding provider unavailable or dimension mismatch"],
                }
        except Exception as exc:
            return {
                "ok": False,
                "embedded": 0,
                "total": 0,
                "model": self.provider.model_name,
                "dimensions": self.provider.dimensions,
                "errors": [str(exc)],
            }

        await self.session.execute(
            text("SELECT set_config('app.matter_id', :mid, true)"),
            {"mid": matter_id},
        )
        rows = (
            await self.session.execute(
                text(
                    """
                    SELECT id, content
                    FROM legal_platform.legal_chunk
                    WHERE matter_id = CAST(:mid AS uuid) AND document_id = :doc_id
                    ORDER BY chunk_index ASC
                    """
                ),
                {"mid": matter_id, "doc_id": legal_document_id},
            )
        ).mappings().all()

        chunks = [dict(r) for r in rows]
        if not chunks:
            return {"ok": True, "embedded": 0, "total": 0, "model": self.provider.model_name}

        embedded = 0
        errors: list[str] = []
        for i in range(0, len(chunks), max(1, batch_size)):
            batch = chunks[i : i + batch_size]
            texts = [str(c.get("content") or "") for c in batch]
            try:
                vectors = await self.embed_texts(texts)
            except Exception as exc:
                log.warning("chunk_embedding_batch_failed", doc_id=legal_document_id, error=str(exc))
                errors.append(str(exc))
                continue
            for chunk, vec in zip(batch, vectors, strict=False):
                if not vec:
                    continue
                if len(vec) != self.provider.dimensions:
                    errors.append(f"chunk {chunk['id']} dimension mismatch: {len(vec)}")
                    continue
                vec_lit = "[" + ",".join(str(float(x)) for x in vec) + "]"
                await self.session.execute(
                    text(
                        """
                        UPDATE legal_platform.legal_chunk
                        SET embedding = CAST(:emb AS vector(1024)),
                            meta = COALESCE(meta, '{}'::jsonb) || CAST(:meta AS jsonb),
                            updated_at = now()
                        WHERE id = :id AND matter_id = CAST(:mid AS uuid)
                        """
                    ),
                    {
                        "emb": vec_lit,
                        "meta": f'{{"embedding_model":"{self.provider.model_name}","embedding_dimensions":{self.provider.dimensions}}}',

                        "id": int(chunk["id"]),
                        "mid": matter_id,
                    },
                )
                embedded += 1
        await self.session.commit()
        return {
            "ok": len(errors) == 0,
            "embedded": embedded,
            "total": len(chunks),
            "model": self.provider.model_name,
            "dimensions": self.provider.dimensions,
            "errors": errors[:10],
        }


async def get_embedding_service(session: AsyncSession | None = None) -> EmbeddingService:
    """Factory for embedding service with appropriate provider."""
    if session is not None:
        return EmbeddingService(provider=PGVectorEmbeddingProvider(session), session=session)
    return EmbeddingService()