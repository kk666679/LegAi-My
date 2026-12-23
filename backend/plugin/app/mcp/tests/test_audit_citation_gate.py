from __future__ import annotations

import pytest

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
async def test_audit_event_emitted_for_research_with_citation_counts(monkeypatch):
    def fake_eval(citations):
        return [
            {"citation": citations[0]["citation"], "status": "verified", "source_id": "lom-act-1", "note": None, "provenance": {"source_id": "lom-act-1", "snapshot_hash": "h", "snapshot_id": "s", "domain": None, "verified_at": None, "source_url": None, "effective_status": "in_force"}, "reasons": []},
            {"citation": citations[1]["citation"], "status": "unverified", "source_id": "lom-act-2", "note": "metadata only", "provenance": None, "reasons": ["Legislative content not verified"]},
            {"citation": citations[2]["citation"], "status": "unknown", "source_id": None, "note": "No matching record in verified LOM catalog.", "provenance": None, "reasons": ["Citation not found in verified catalog"]},
        ]

    monkeypatch.setattr("app.mcp.services.research_service.evaluate_citations", fake_eval)
    monkeypatch.setattr("app.mcp.services.research_service.get_sessionmaker", lambda: _FakeSessionMaker([
        {"id": "c1", "document_id": "d1", "content": "a", "source_id": "lom-act-1", "citation": "Act 1", "title": "A", "score": 0.9},
        {"id": "c2", "document_id": "d2", "content": "b", "source_id": "lom-act-2", "citation": "Act 2", "title": "B", "score": 0.8},
        {"id": "c3", "document_id": "d3", "content": "c", "source_id": "lom-act-9999", "citation": "Act 9999", "title": "C", "score": 0.7},
    ]))

    audit = _FakeAudit()
    svc = ResearchService(audit=audit)
    out = await svc.search(query="employment", matter_id="m-1", actor_id="u-1", tenant_id="t-1")

    assert len(audit.events) == 1
    ev = audit.events[0]
    assert ev["tool"] == "research.citation_gate"
    assert ev["actor_id"] == "u-1"
    assert ev["matter_id"] == "m-1"
    details = ev["details"]
    assert details["action"] == "research.citation_gate"
    assert details["tenant_id"] == "t-1"
    assert details["query_id"] == out["query_id"]
    assert details["total_citations"] == 3
    assert details["verified"] == 1
    assert details["unverified"] == 1
    assert details["unknown"] == 1
    assert isinstance(details["warnings"], list)
    # unknown removed from results, verified+unverified kept in citations
    assert [c["status"] for c in out["citations"]] == ["verified", "unverified"]
