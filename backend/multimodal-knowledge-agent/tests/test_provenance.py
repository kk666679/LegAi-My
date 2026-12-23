from legal_kb.provenance import build_chunk, sha256_text
from legal_kb.schemas import (
    EffectiveStatus,
    LegalRecord,
    SourceTimeline,
    SystemTimeline,
    Verification,
    VerificationState,
)


def test_chunk_inherits_source_timeline_and_gets_own_hash():
    rec = LegalRecord(
        id='lom-act-889',
        actNo=889,
        titleEn='CYBERCRIMES ACT 2026',
        sourceTimeline=SourceTimeline(effectiveStatus=EffectiveStatus.not_yet, publishedAt='2026-12-11'),
        systemTimeline=SystemTimeline(sourceSnapshotId='snap-a'),
        verification=Verification(sourceVerification=VerificationState.verified, contentVerification=VerificationState.metadata_only, statusVerification=VerificationState.verified),
    )
    chunk = build_chunk(record=rec, chunk_id='c1', section='1', text='Actual section text', source_snapshot_id='snap-a', embedding_model='mxbai-embed-large')
    assert chunk.parentRecordId == 'lom-act-889'
    assert chunk.sourceTimeline.effectiveStatus == EffectiveStatus.not_yet
    assert chunk.systemTimeline.contentHash == sha256_text('Actual section text')
    assert chunk.systemTimeline.embeddingModel == 'mxbai-embed-large'
    assert chunk.legalReference.actNo == 889
    assert chunk.legalReference.section == '1'
