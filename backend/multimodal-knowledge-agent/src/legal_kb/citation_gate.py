from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from .schemas import (
    CitationCheckResult,
    EffectiveStatus,
    LegalRecord,
    SourceTimeline,
    SystemTimeline,
    VerificationState,
)

MAX_VERIFICATION_AGE = timedelta(days=30)
VALID_STATUSES = {
    EffectiveStatus.in_force.value,
    EffectiveStatus.not_yet.value,
    EffectiveStatus.partially_in_force.value,
    EffectiveStatus.repealed.value,
}


def _parse_dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    return None


def _parse_date(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        try:
            return datetime.fromisoformat(s)
        except ValueError:
            return None
    return None


def check_legal_citation(
    record: LegalRecord | dict[str, Any],
    requested_date: datetime | str | None = None,
    *,
    max_age: timedelta = MAX_VERIFICATION_AGE,
    now: datetime | None = None,
) -> CitationCheckResult:
    if isinstance(record, dict):
        ver = record.get("verification")
        if isinstance(ver, dict):
            sv = ver.get("statusVerification")
            allowed = {e.value for e in VerificationState}
            if sv not in allowed:
                record = {**record, "verification": {**ver, "statusVerification": VerificationState.unverified.value}}
        rec = LegalRecord.model_validate(record)
    else:
        rec = record
    source: SourceTimeline = rec.sourceTimeline
    system: SystemTimeline = rec.systemTimeline
    verification = rec.verification
    reasons: list[str] = []

    if verification.sourceVerification != VerificationState.verified:
        reasons.append("Official source not verified")
    if verification.contentVerification != VerificationState.verified:
        reasons.append("Legislative content not verified")
    if verification.statusVerification != VerificationState.verified:
        reasons.append("Legal status not verified")

    status = source.effectiveStatus.value
    if status not in VALID_STATUSES:
        reasons.append("Unknown legal status")

    verified_at = _parse_dt(system.verifiedAt)
    if not verified_at:
        reasons.append("Missing verification timestamp")
    else:
        ref_now = now or datetime.now(UTC)
        if ref_now - verified_at > max_age:
            reasons.append("Verification is stale")

    if requested_date is not None:
        req = _parse_date(requested_date)
        if req is None:
            reasons.append("Invalid requested date")
        else:
            commenced = _parse_date(source.commencedAt)
            if status in {EffectiveStatus.not_yet.value, EffectiveStatus.partially_in_force.value}:
                if not commenced:
                    reasons.append("Commencement date unknown for requested-date evaluation")
                elif req < commenced:
                    reasons.append("Act was not yet in force on requested date")
            elif status == EffectiveStatus.in_force.value:
                # If commencement is known and requested date predates it, block.
                if commenced and req < commenced:
                    reasons.append("Act was not yet in force on requested date")
                # If commencement unknown, we cannot prove point-in-time applicability.
                if not commenced:
                    reasons.append("Commencement date unknown for requested-date evaluation")
            elif status == EffectiveStatus.repealed.value:
                # Historical lookup needs repeal/effective date model; block authoritative current-law use.
                pass

    # Current-law authoritative citation is blocked for not-yet/repealed/unknown/partial.
    if status == EffectiveStatus.not_yet.value:
        reasons.append("Act not yet in force")
    if status == EffectiveStatus.repealed.value:
        reasons.append("Act repealed (historical only)")
    if status == EffectiveStatus.partially_in_force.value:
        reasons.append("Act only partially in force; provision-level commencement required")

    seen: set[str] = set()
    uniq: list[str] = []
    for r in reasons:
        if r not in seen:
            uniq.append(r)
            seen.add(r)

    return CitationCheckResult(
        citationAllowed=len(uniq) == 0,
        reasons=uniq,
        effectiveStatus=status,
        sourceTimeline=source,
        systemTimeline=system,
    )
