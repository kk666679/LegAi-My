from datetime import datetime, timedelta, timezone

from legal_kb.citation_gate import check_legal_citation
from legal_kb.schemas import LegalRecord, SourceTimeline, SystemTimeline, Verification, VerificationState, EffectiveStatus


def verified_record(**overrides):
    base = dict(
        id="lom-act-1",
        actNo=1,
        titleEn="TEST ACT",
        sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.in_force, commencedAt="2000-01-01"),
        systemTimeline=SystemTimeline(verifiedAt=datetime.now(timezone.utc).isoformat(), sourceSnapshotId="snap-1"),
        verification=Verification(
            sourceVerification=VerificationState.verified,
            contentVerification=VerificationState.verified,
            statusVerification=VerificationState.verified,
        ),
    )
    base.update(overrides)
    return LegalRecord(**base)


def test_allows_verified_current_record():
    r = check_legal_citation(verified_record())
    assert r.citationAllowed is True
    assert r.reasons == []


def test_blocks_metadata_only():
    rec = verified_record(verification=Verification(
        sourceVerification=VerificationState.verified,
        contentVerification=VerificationState.metadata_only,
        statusVerification=VerificationState.verified,
    ))
    r = check_legal_citation(rec)
    assert r.citationAllowed is False
    assert "Legislative content not verified" in r.reasons


def test_blocks_stale_verification():
    old = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    rec = verified_record(systemTimeline=SystemTimeline(verifiedAt=old, sourceSnapshotId="snap-1"))
    r = check_legal_citation(rec)
    assert r.citationAllowed is False
    assert "Verification is stale" in r.reasons


def test_blocks_not_yet_in_force():
    rec = verified_record(sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.not_yet, publishedAt="2026-12-11"))
    r = check_legal_citation(rec)
    assert r.citationAllowed is False
    assert "Act not yet in force" in r.reasons


def test_blocks_repealed_for_current_citation():
    rec = verified_record(sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.repealed))
    r = check_legal_citation(rec)
    assert r.citationAllowed is False
    assert "Act repealed (historical only)" in r.reasons


def test_blocks_unknown_status():
    rec = verified_record(sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.status_unverified))
    r = check_legal_citation(rec)
    assert r.citationAllowed is False
    assert "Unknown legal status" in r.reasons


def test_blocks_when_not_in_force_on_requested_date():
    rec = verified_record(sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.in_force, commencedAt="2020-01-01"))
    r = check_legal_citation(rec, requested_date="2019-01-01")
    assert r.citationAllowed is False
    assert "Act was not yet in force on requested date" in r.reasons


def test_blocks_requested_date_when_commencement_unknown():
    rec = verified_record(sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.in_force, commencedAt=None))
    r = check_legal_citation(rec, requested_date="2019-01-01")
    assert r.citationAllowed is False
    assert "Commencement date unknown for requested-date evaluation" in r.reasons
