from __future__ import annotations

import pytest

from app.mcp.exceptions import UnverifiedAnswerError
from app.mcp.services.drafting_service import DraftingService


class _FakeAudit:
    def __init__(self):
        self.events = []

    async def emit(self, **kwargs):
        self.events.append(kwargs)


@pytest.mark.asyncio
async def test_drafting_all_citations_verified(monkeypatch):
    def fake_eval(citations):
        return [{
            "citation": c["citation"],
            "status": "verified",
            "source_id": c.get("source_id") or "lom-act-1",
            "note": None,
            "provenance": {"source_id": "lom-act-1", "snapshot_hash": "abc", "snapshot_id": "lom-2026-03-23", "domain": "test", "verified_at": "2026-01-01T00:00:00Z", "source_url": "https://example.test", "effective_status": "in_force"},
            "reasons": [],
        } for c in citations]

    monkeypatch.setattr("app.mcp.services.drafting_service.evaluate_citations", fake_eval)

    svc = DraftingService(audit=_FakeAudit())
    out = await svc.draft(instruction="draft memo", document_type="memo", citations=[{"citation": "Act 1", "source_id": "lom-act-1"}])
    assert out["verification_status"] == "verified"
    assert out["warnings"] == []
    assert out["requires_human_approval"] is False
    assert out["citations"][0]["status"] == "verified"


@pytest.mark.asyncio
async def test_drafting_unknown_citation_removed_with_warning_and_requires_approval(monkeypatch):
    def fake_eval(citations):
        out = []
        for c in citations:
            if c["citation"] == "Act 1":
                out.append({"citation": "Act 1", "status": "verified", "source_id": "lom-act-1", "note": None, "provenance": {"source_id": "lom-act-1", "snapshot_hash": "abc", "snapshot_id": "s1", "domain": None, "verified_at": None, "source_url": None, "effective_status": "in_force"}, "reasons": []})
            else:
                out.append({"citation": c["citation"], "status": "unknown", "source_id": c.get("source_id"), "note": "No matching record in verified LOM catalog.", "provenance": None, "reasons": ["Citation not found in verified catalog"]})
        return out

    monkeypatch.setattr("app.mcp.services.drafting_service.evaluate_citations", fake_eval)

    svc = DraftingService(audit=_FakeAudit())
    out = await svc.draft(instruction="draft memo", citations=[{"citation": "Act 1"}, {"citation": "Act 9999"}])
    assert [c["status"] for c in out["citations"]] == ["verified"]
    assert any("removed" in w.lower() and "9999" in w for w in out["warnings"])
    assert out["requires_human_approval"] is True


@pytest.mark.asyncio
async def test_drafting_all_unknown_refuses(monkeypatch):
    def fake_eval(citations):
        return [{"citation": c["citation"], "status": "unknown", "source_id": c.get("source_id"), "note": "No matching record in verified LOM catalog.", "provenance": None, "reasons": ["Citation not found in verified catalog"]} for c in citations]

    monkeypatch.setattr("app.mcp.services.drafting_service.evaluate_citations", fake_eval)

    svc = DraftingService(audit=_FakeAudit())
    with pytest.raises(UnverifiedAnswerError):
        await svc.draft(instruction="draft memo", citations=[{"citation": "Act 9999"}])


@pytest.mark.asyncio
async def test_drafting_unknown_sets_requires_human_approval(monkeypatch):
    def fake_eval(citations):
        return [
            {"citation": citations[0]["citation"], "status": "unverified", "source_id": "lom-act-265", "note": "Legislative content not verified", "provenance": None, "reasons": ["Legislative content not verified"]},
            {"citation": citations[1]["citation"], "status": "unknown", "source_id": None, "note": "No matching record in verified LOM catalog.", "provenance": None, "reasons": ["Citation not found in verified catalog"]},
        ]

    monkeypatch.setattr("app.mcp.services.drafting_service.evaluate_citations", fake_eval)

    svc = DraftingService(audit=_FakeAudit())
    out = await svc.draft(instruction="Use Employment Act 1955 · s.14 and Act 9999", citations=["Employment Act 1955", "Act 9999"])
    assert out["requires_human_approval"] is True
    assert any("removed" in w.lower() for w in out["warnings"])
    assert any(c["status"] == "unverified" for c in out["citations"])
