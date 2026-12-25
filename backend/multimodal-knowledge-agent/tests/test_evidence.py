from datetime import UTC, datetime

from legal_kb.evidence import build_legal_evidence
from legal_kb.schemas import (
    EffectiveStatus,
    LegalRecord,
    SourceTimeline,
    SystemTimeline,
    Verification,
    VerificationState,
)


def test_evidence_object_blocks_unverified():
    rec = LegalRecord(
        id='lom-act-136',
        actNo=136,
        sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.status_unverified),
        systemTimeline=SystemTimeline(),
        verification=Verification(),
    )
    ev = build_legal_evidence(rec, citation_id='citation-001', provision='Section 10')
    assert ev['citationId'] == 'citation-001'
    assert ev['actNo'] == 136
    assert ev['provision'] == 'Section 10'
    assert ev['verification']['citationAllowed'] is False
    assert ev['verification']['sourceVerified'] is False
    assert ev['verification']['contentVerified'] is False
    assert ev['verification']['statusVerified'] is False
    assert ev['sourceTimeline']['effectiveStatus'] == 'status_unverified'


def test_evidence_object_allows_fully_verified():
    rec = LegalRecord(
        id='lom-act-1',
        actNo=1,
        sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.in_force, commencedAt='2000-01-01'),
        systemTimeline=SystemTimeline(verifiedAt=datetime.now(UTC).isoformat(), sourceSnapshotId='snap-1'),
        verification=Verification(
            sourceVerification=VerificationState.verified,
            contentVerification=VerificationState.verified,
            statusVerification=VerificationState.verified,
        ),
    )
    ev = build_legal_evidence(rec, citation_id='c2', provision='s.1')
    assert ev['verification']['citationAllowed'] is True
    assert ev['verification']['reasons'] == []
