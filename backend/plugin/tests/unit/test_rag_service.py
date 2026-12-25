from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.services.rag import RAGService


class _FakeRetrieval:
    def __init__(self, rows):
        self.rows = rows

    async def hybrid_search(self, **kwargs):
        return self.rows


@pytest.mark.asyncio
async def test_rag_service_fallback_when_llm_unconfigured(monkeypatch):
    from app.services import rag as rag_mod

    monkeypatch.setattr(rag_mod.settings, "tgi_small_url", "")
    svc = RAGService(session=AsyncMock())
    svc.retrieval = _FakeRetrieval([  # type: ignore[assignment]
        {"id": 1, "document_id": 10, "source_id": "S1", "citation": "C1", "title": "T", "content": "Evidence text", "rrf_score": 0.9}
    ])
    out = await svc.query(matter_id="00000000-0000-0000-0000-000000000001", query="test", top_k=3)
    assert out["retrieval_count"] == 1
    assert out["draft_only"] is True
    assert out["grounded"] is True
    assert out["citations"][0]["source_id"] == "S1"
    assert "draft assistance" in out["answer"].lower() or "draft answer" in out["answer"].lower()
