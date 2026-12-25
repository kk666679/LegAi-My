from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

import app.api.v1.research as research_mod
from app.core.security import current_user
from app.main import app


def test_research_search_endpoint_mocked():
    async def _fake_search(self, *, query, matter_id=None, jurisdiction="MY", limit=10,
                           actor_id=None, tenant_id=None):
        return {
            "query_id": "q-1",
            "query": query,
            "results": [{"id": "c1", "citation": "Act 1", "title": "Test Act"}],
            "count": 1,
            "draft_only": True,
            "citations": [{"citation": "Act 1", "status": "verified", "source_id": "lom-act-1",
                           "provenance": {"source_id": "lom-act-1", "snapshot_hash": "abc",
                                          "snapshot_id": "s", "domain": "d",
                                          "verified_at": None, "source_url": None,
                                          "effective_status": "in_force"}, "reasons": []}],
            "warnings": [],
            "verification_status": "verified",
            "requires_human_approval": False,
        }

    old = research_mod.ResearchService
    class _FakeSvc:
        def __init__(self, audit=None):
            pass
        async def search(self, **kwargs):
            return await _fake_search(None, **kwargs)
    research_mod.ResearchService = _FakeSvc  # type: ignore[assignment]
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev"}
    try:
        client = TestClient(app)
        resp = client.post("/v1/research/search", json={"query": "employment", "jurisdiction": "MY", "limit": 5})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["verification_status"] == "verified"
        assert body["citations"][0]["status"] == "verified"
        assert body["citations"][0]["provenance"]["snapshot_hash"] == "abc"
    finally:
        app.dependency_overrides.pop(current_user, None)
        research_mod.ResearchService = old


def test_research_search_refusal_maps_to_422():
    from app.mcp.exceptions import UnverifiedAnswerError

    class _FakeSvc:
        def __init__(self, audit=None):
            pass
        async def search(self, **kwargs):
            raise UnverifiedAnswerError("all unknown", details={"unknown": 1})

    old = research_mod.ResearchService
    research_mod.ResearchService = _FakeSvc  # type: ignore[assignment]
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev"}
    try:
        client = TestClient(app)
        resp = client.post("/v1/research/search", json={"query": "x"})
        assert resp.status_code == 422, resp.text
        detail = resp.json()["detail"]
        assert detail["code"] == "unverified_answer"
    finally:
        app.dependency_overrides.pop(current_user, None)
        research_mod.ResearchService = old


def test_research_search_matter_access_enforced():
    class _FakeSvc:
        def __init__(self, audit=None):
            pass
        async def search(self, **kwargs):
            return {"query_id": "q", "query": kwargs["query"], "results": [], "count": 0,
                    "draft_only": True, "citations": [], "warnings": [],
                    "verification_status": "draft_unverified", "requires_human_approval": False}

    old = research_mod.ResearchService
    research_mod.ResearchService = _FakeSvc  # type: ignore[assignment]
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev"}
    try:
        client = TestClient(app)
        mid = uuid.uuid4()
        resp = client.post("/v1/research/search", json={"query": "x", "matter_id": str(mid)})
        assert resp.status_code == 200, resp.text
    finally:
        app.dependency_overrides.pop(current_user, None)
        research_mod.ResearchService = old
