from __future__ import annotations

import pytest

from app.mcp.kb import citation_resolver
from app.mcp.kb import load_source_snapshot_hashes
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
    async def emit(self, **kwargs):
        return None


@pytest.mark.asyncio
async def test_verified_citation_has_provenance_snapshot_hash(monkeypatch):
    """Verified citations must carry provenance with snapshot_hash from source_snapshot_hashes.json."""
    snapshot_hashes = load_source_snapshot_hashes()
    expected_hash = snapshot_hashes["lom_principal_acts_catalog.json"]["sha256"]

    fully_verified_record = {
        "id": "lom-act-1",
        "actNo": 1,
        "titleEn": "TEST ACT",
        "titleMs": "AKTA UJIAN",
        "jurisdiction": "Malaysia",
        "source": "LOM_AGC",
        "sourceUrl": "https://lom.agc.gov.my/act-detail.php?act=1",
        "agcDetailUrl": "https://lom.agc.gov.my/act-detail.php?act=1",
        "sourceTimeline": {
            "royalAssentAt": None,
            "publishedAt": "2000-01-01",
            "commencedAt": "2000-01-01",
            "effectiveStatus": "in_force",
            "amendmentHistory": [],
            "revisionVersion": None,
            "commencementRemark": None,
            "territorialScope": None,
        },
        "systemTimeline": {
            "retrievedAt": None,
            "sourceSnapshotId": "lom-2026-03-23",
            "verifiedAt": "2026-12-01T00:00:00+00:00",
            "verifiedBy": "test",
            "indexedAt": None,
            "embeddingModel": None,
            "contentHash": None,
        },
        "verification": {
            "sourceVerification": "verified",
            "contentVerification": "verified",
            "statusVerification": "verified",
            "verificationRequired": True,
        },
        "domains": ["test_domain"],
    }

    monkeypatch.setattr(citation_resolver, "verified_catalog_by_id", lambda: {"lom-act-1": fully_verified_record})
    monkeypatch.setattr(citation_resolver, "verified_catalog_by_act_no", lambda: {1: fully_verified_record})
    monkeypatch.setattr(citation_resolver, "unverified_records_by_id", lambda: {})
    # evaluate_citations imported into service module; patch both
    monkeypatch.setattr("app.mcp.services.research_service.evaluate_citations", citation_resolver.evaluate_citations)
    monkeypatch.setattr("app.mcp.services.research_service.get_sessionmaker", lambda: _FakeSessionMaker([
        {"id": "c1", "document_id": "d1", "content": "text", "source_id": "lom-act-1", "citation": "Act 1", "title": "TEST ACT", "score": 0.9}
    ]))

    svc = ResearchService(audit=_FakeAudit())
    out = await svc.search(query="test act")

    assert out["citations"], "expected at least one citation verdict"
    v = out["citations"][0]
    assert v["status"] == "verified"
    assert v["provenance"] is not None
    assert v["provenance"]["snapshot_hash"] == expected_hash
    assert v["provenance"]["source_id"] == "lom-act-1"
    assert v["provenance"]["domain"] == "test_domain"
