from __future__ import annotations

import pytest

from app.mcp.exceptions import UnverifiedAnswerError
from app.mcp.services.research_service import ResearchService


class _FakeResult:
    def mappings(self):
        return self

    def all(self):
        return self._rows

    def __init__(self, rows):
        self._rows = rows


class _FakeSession:
    def __init__(self, rows):
        self._rows = rows

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def execute(self, sql, params=None):
        q = str(sql)
        if "set_config" in q:
            return _FakeResult([])
        return _FakeResult(self._rows)


class _FakeSessionMaker:
    def __init__(self, rows):
        self._rows = rows

    def __call__(self):
        return _FakeSession(self._rows)


class _FakeAudit:
    def __init__(self):
        self.events = []

    async def emit(self, **kwargs):
        self.events.append(kwargs)


@pytest.mark.asyncio
async def test_research_all_citations_verified(monkeypatch):
    # Act 889 exists in catalog and is source-verified but status/content not fully verified
    # so it will be marked unverified by gate. Use a synthetic "fully verified" record by monkeypatching resolver.
    from app.mcp.kb import citation_resolver

    def fake_eval(citations):
        return [{
            "citation": c["citation"],
            "status": "verified",
            "source_id": c.get("source_id"),
            "note": None,
            "provenance": {"source_id": c.get("source_id") or "lom-act-1", "snapshot_hash": "abc", "snapshot_id": "lom-2026-03-23", "domain": "test", "verified_at": "2026-01-01T00:00:00Z", "source_url": "https://example.test", "effective_status": "in_force"},
            "reasons": [],
        } for c in citations]

    monkeypatch.setattr(citation_resolver, "evaluate_citations", fake_eval)
    monkeypatch.setattr("app.mcp.services.research_service.evaluate_citations", fake_eval)
    monkeypatch.setattr("app.mcp.services.research_service.get_sessionmaker", lambda: _FakeSessionMaker([
        {"id": "c1", "document_id": "d1", "content": "text", "source_id": "lom-act-1", "citation": "Act 1", "title": "Test Act", "score": 0.9}
    ]))

    svc = ResearchService(audit=_FakeAudit())
    out = await svc.search(query="test")
    assert out["verification_status"] == "verified"
    assert out["warnings"] == []
    assert len(out["citations"]) == 1
    assert out["citations"][0]["status"] == "verified"
    assert out["citations"][0]["provenance"]["snapshot_hash"] == "abc"


@pytest.mark.asyncio
async def test_research_unknown_citation_removed_with_warning(monkeypatch):
    from app.mcp.kb import citation_resolver

    def fake_eval(citations):
        out = []
        for c in citations:
            if c["citation"] == "Act 1":
                out.append({"citation": "Act 1", "status": "verified", "source_id": "lom-act-1", "note": None, "provenance": {"source_id": "lom-act-1", "snapshot_hash": "abc", "snapshot_id": "s1", "domain": None, "verified_at": None, "source_url": None, "effective_status": "in_force"}, "reasons": []})
            else:
                out.append({"citation": c["citation"], "status": "unknown", "source_id": c.get("source_id"), "note": "No matching record in verified LOM catalog.", "provenance": None, "reasons": ["Citation not found in verified catalog"]})
        return out

    monkeypatch.setattr("app.mcp.services.research_service.evaluate_citations", fake_eval)
    monkeypatch.setattr("app.mcp.services.research_service.get_sessionmaker", lambda: _FakeSessionMaker([
        {"id": "c1", "document_id": "d1", "content": "ok", "source_id": "lom-act-1", "citation": "Act 1", "title": "Known", "score": 0.9},
        {"id": "c2", "document_id": "d2", "content": "bad", "source_id": "lom-act-9999", "citation": "Act 9999", "title": "Unknown", "score": 0.8},
    ]))

    svc = ResearchService(audit=_FakeAudit())
    out = await svc.search(query="test")
    assert len(out["results"]) == 1
    assert out["results"][0]["citation"] == "Act 1"
    assert any("removed" in w.lower() and "9999" in w for w in out["warnings"])
    statuses = [c["status"] for c in out["citations"]]
    assert statuses == ["verified"]


@pytest.mark.asyncio
async def test_research_all_unknown_refuses(monkeypatch):
    def fake_eval(citations):
        return [{"citation": c["citation"], "status": "unknown", "source_id": c.get("source_id"), "note": "No matching record in verified LOM catalog.", "provenance": None, "reasons": ["Citation not found in verified catalog"]} for c in citations]

    monkeypatch.setattr("app.mcp.services.research_service.evaluate_citations", fake_eval)
    monkeypatch.setattr("app.mcp.services.research_service.get_sessionmaker", lambda: _FakeSessionMaker([
        {"id": "c1", "document_id": "d1", "content": "bad", "source_id": "lom-act-9999", "citation": "Act 9999", "title": "Unknown", "score": 0.9},
    ]))

    svc = ResearchService(audit=_FakeAudit())
    with pytest.raises(UnverifiedAnswerError) as exc:
        await svc.search(query="test")
    assert exc.value.code == "unverified_answer"
    assert exc.value.details["unknown"] == 1
