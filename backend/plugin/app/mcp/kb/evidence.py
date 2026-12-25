from __future__ import annotations

from typing import Any

from .citation_gate import check_legal_citation
from .schemas import LegalRecord


def build_legal_evidence(
    record: LegalRecord | dict[str, Any],
    *,
    citation_id: str,
    provision: str | None = None,
    requested_date: str | None = None,
) -> dict[str, Any]:
    rec = record if isinstance(record, LegalRecord) else LegalRecord.model_validate(record)
    gate = check_legal_citation(rec, requested_date=requested_date)
    v = rec.verification
    return {
        "citationId": citation_id,
        "actNo": rec.actNo,
        "provision": provision,
        "sourceUrl": rec.sourceUrl,
        "sourceTimeline": gate.sourceTimeline.model_dump(mode="json"),
        "systemTimeline": gate.systemTimeline.model_dump(mode="json"),
        "verification": {
            "sourceVerified": v.sourceVerification.value == "verified",
            "contentVerified": v.contentVerification.value == "verified",
            "statusVerified": v.statusVerification.value == "verified",
            "citationAllowed": gate.citationAllowed,
            "reasons": gate.reasons,
        },
        "effectiveStatus": gate.effectiveStatus,
    }
