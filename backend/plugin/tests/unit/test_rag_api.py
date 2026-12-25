from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

import app.main as main_mod
from app.core.security import current_user
from app.main import app


def test_rag_query_endpoint_mocked():
    async def _fake_query(self, **kwargs):
        return {
            "answer": "Draft answer [S1]",
            "sources": [{"source_id": "S1", "citation": "S1", "excerpt": "e", "score": 1.0}],
            "citations": [{"citation": "S1", "source_id": "S1"}],
            "draft_only": True,
            "verification_status": "draft_unverified",
            "retrieval_count": 1,
            "model": None,
            "grounded": True,
        }

    old = main_mod.RAGService.query
    main_mod.RAGService.query = _fake_query  # type: ignore[assignment]
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev"}
    try:
        client = TestClient(app)
        matter_id = uuid.uuid4()
        resp = client.post(f"/v1/matters/{matter_id}/rag/query", json={"query": "What is PDPA?"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["draft_only"] is True
        assert body["retrieval_count"] == 1
        assert body["sources"][0]["source_id"] == "S1"
    finally:
        app.dependency_overrides.pop(current_user, None)
        main_mod.RAGService.query = old  # type: ignore[assignment]


def test_document_status_endpoint_not_found_shape(monkeypatch):
    async def _fake_status(session, *, matter_id, doc_id):
        return None

    monkeypatch.setattr(main_mod.DocumentService, "get_ingestion_status", _fake_status)
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev"}
    client = TestClient(app)
    matter_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    resp = client.get(f"/v1/matters/{matter_id}/documents/{doc_id}/status")
    app.dependency_overrides.pop(current_user, None)
    assert resp.status_code == 404
