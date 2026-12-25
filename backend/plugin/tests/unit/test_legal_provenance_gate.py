from app.services.legal_provenance import evaluate_citation_gate


def _record(**overrides):
    base = {
        "id": "lom-act-1",
        "actNo": 1,
        "sourceTimeline": {"effectiveStatus": "in_force", "commencedAt": "2000-01-01"},
        "systemTimeline": {"verifiedAt": "2026-12-23T00:00:00Z", "sourceSnapshotId": "snap-1"},
        "verification": {"sourceVerification": "verified", "contentVerification": "verified", "statusVerification": "verified"},
    }
    base.update(overrides)
    return base


def test_allows_verified_current():
    r = evaluate_citation_gate(_record())
    assert r["citationAllowed"] is True
    assert r["reasons"] == []


def test_blocks_metadata_only():
    rec = _record(verification={"sourceVerification": "verified", "contentVerification": "metadata_only", "statusVerification": "verified"})
    r = evaluate_citation_gate(rec)
    assert r["citationAllowed"] is False
    assert "Legislative content not verified" in r["reasons"]


def test_blocks_stale():
    rec = _record(systemTimeline={"verifiedAt": "2020-01-01T00:00:00Z", "sourceSnapshotId": "snap-1"})
    r = evaluate_citation_gate(rec)
    assert r["citationAllowed"] is False
    assert "Verification is stale" in r["reasons"]


def test_blocks_not_yet():
    rec = _record(sourceTimeline={"effectiveStatus": "not_yet", "publishedAt": "2026-12-11"})
    r = evaluate_citation_gate(rec)
    assert r["citationAllowed"] is False
    assert "Act not yet in force" in r["reasons"]


def test_blocks_repealed():
    rec = _record(sourceTimeline={"effectiveStatus": "repealed"})
    r = evaluate_citation_gate(rec)
    assert r["citationAllowed"] is False
    assert "Act repealed (historical only)" in r["reasons"]


def test_blocks_unknown_status():
    rec = _record(sourceTimeline={"effectiveStatus": "status_unverified"})
    r = evaluate_citation_gate(rec)
    assert r["citationAllowed"] is False
    assert "Unknown legal status" in r["reasons"]


def test_blocks_requested_date_before_commencement():
    r = evaluate_citation_gate(_record(), requested_date="1999-01-01")
    assert r["citationAllowed"] is False
    assert "Act was not yet in force on requested date" in r["reasons"]


def test_blocks_missing_commencement_for_requested_date():
    rec = _record(sourceTimeline={"effectiveStatus": "in_force", "commencedAt": None})
    r = evaluate_citation_gate(rec, requested_date="2020-01-01")
    assert r["citationAllowed"] is False
    assert "Commencement date unknown for requested-date evaluation" in r["reasons"]


def test_evidence_shape():
    r = evaluate_citation_gate(_record())
    assert "verification" in r
    assert r["verification"]["sourceVerified"] is True
    assert r["verification"]["contentVerified"] is True
    assert r["verification"]["statusVerified"] is True
