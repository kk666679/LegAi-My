from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from .schemas import LegalChunk, LegalRecord, LegalReference, SourceTimeline, SystemTimeline, VerificationState


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_chunk(
    *,
    record: LegalRecord | dict[str, Any],
    chunk_id: str,
    section: str | None = None,
    subsection: str | None = None,
    text: str,
    language: str = "unknown",
    retrieved_at: datetime | str | None = None,
    source_snapshot_id: str | None = None,
    verified_at: datetime | str | None = None,
    verified_by: str | None = None,
    indexed_at: datetime | str | None = None,
    embedding_model: str | None = None,
    content_verification: VerificationState = VerificationState.unverified,
) -> LegalChunk:
    rec = record if isinstance(record, LegalRecord) else LegalRecord.model_validate(record)
    # Chunks inherit source timeline; system timeline is chunk-specific.
    content_hash = sha256_text(text)
    sys = SystemTimeline(
        retrievedAt=retrieved_at or rec.systemTimeline.retrievedAt,
        sourceSnapshotId=source_snapshot_id or rec.systemTimeline.sourceSnapshotId,
        verifiedAt=verified_at,
        verifiedBy=verified_by,
        indexedAt=indexed_at,
        embeddingModel=embedding_model,
        contentHash=content_hash,
    )
    ref = LegalReference(
        actNo=rec.actNo,
        section=section,
        subsection=subsection,
        revisionVersion=rec.sourceTimeline.revisionVersion,
    )
    return LegalChunk(
        chunkId=chunk_id,
        parentRecordId=rec.id,
        legalReference=ref,
        sourceTimeline=rec.sourceTimeline.model_copy(deep=True),
        systemTimeline=sys,
        contentVerification=content_verification,
        text=text,
        language=language,  # type: ignore[arg-type]
    )


def chunk_manifest(chunk: LegalChunk) -> dict[str, Any]:
    """Minimal provenance manifest for audit/storage."""
    return {
        "chunkId": chunk.chunkId,
        "parentRecordId": chunk.parentRecordId,
        "contentHash": chunk.systemTimeline.contentHash,
        "sourceSnapshotId": chunk.systemTimeline.sourceSnapshotId,
        "embeddingModel": chunk.systemTimeline.embeddingModel,
        "indexedAt": chunk.systemTimeline.indexedAt,
        "contentVerification": chunk.contentVerification.value,
        "effectiveStatus": chunk.sourceTimeline.effectiveStatus.value,
    }
