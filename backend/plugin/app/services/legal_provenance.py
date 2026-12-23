from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.legal_provenance import LegalCitationAudit, LegalRecordProvenance

MAX_VERIFICATION_AGE = timedelta(days=30)
VALID_STATUSES = {"in_force", "not_yet", "partially_in_force", "repealed"}


def _parse_dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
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
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def evaluate_citation_gate(record: dict[str, Any], requested_date: str | None = None) -> dict[str, Any]:
    """Pure gate. Record is a normalized legal provenance dict."""
    source = record.get("sourceTimeline") or {}
    system = record.get("systemTimeline") or {}
    verification = record.get("verification") or {}
    reasons: list[str] = []

    if verification.get("sourceVerification") != "verified":
        reasons.append("Official source not verified")
    if verification.get("contentVerification") != "verified":
        reasons.append("Legislative content not verified")
    if verification.get("statusVerification") != "verified":
        reasons.append("Legal status not verified")

    status = source.get("effectiveStatus")
    if status not in VALID_STATUSES:
        reasons.append("Unknown legal status")

    verified_at = _parse_dt(system.get("verifiedAt"))
    if not verified_at:
        reasons.append("Missing verification timestamp")
    else:
        if datetime.now(timezone.utc) - verified_at > MAX_VERIFICATION_AGE:
            reasons.append("Verification is stale")

    if requested_date is not None:
        req = _parse_date(requested_date)
        if req is None:
            reasons.append("Invalid requested date")
        else:
            commenced = _parse_date(source.get("commencedAt"))
            if status in {"not_yet", "partially_in_force", "in_force"}:
                if not commenced:
                    reasons.append("Commencement date unknown for requested-date evaluation")
                elif req < commenced:
                    reasons.append("Act was not yet in force on requested date")

    if status == "not_yet":
        reasons.append("Act not yet in force")
    if status == "repealed":
        reasons.append("Act repealed (historical only)")
    if status == "partially_in_force":
        reasons.append("Act only partially in force; provision-level commencement required")

    seen = set()
    uniq = []
    for r in reasons:
        if r not in seen:
            uniq.append(r)
            seen.add(r)

    return {
        "citationAllowed": len(uniq) == 0,
        "reasons": uniq,
        "effectiveStatus": status,
        "sourceTimeline": source,
        "systemTimeline": system,
        "verification": {
            "sourceVerified": verification.get("sourceVerification") == "verified",
            "contentVerified": verification.get("contentVerification") == "verified",
            "statusVerified": verification.get("statusVerification") == "verified",
        },
    }


class LegalProvenanceService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_record(self, record_key: str) -> LegalRecordProvenance | None:
        return (await self.session.execute(
            select(LegalRecordProvenance).where(LegalRecordProvenance.record_key == record_key)
        )).scalar_one_or_none()

    async def upsert_record(self, payload: dict[str, Any]) -> LegalRecordProvenance:
        existing = await self.get_record(payload["record_key"])
        obj = existing or LegalRecordProvenance(record_key=payload["record_key"])
        for field in [
            "act_no", "title_en", "title_ms", "jurisdiction", "source", "source_url",
            "royal_assent_at", "published_at", "commenced_at", "effective_status",
            "amendment_history", "revision_version", "commencement_remark", "territorial_scope",
            "retrieved_at", "source_snapshot_id", "verified_at", "verified_by", "indexed_at",
            "embedding_model", "content_hash", "source_verified", "content_verified",
            "status_verified", "verification_required", "verification_evidence", "domains", "meta",
        ]:
            if field in payload:
                setattr(obj, field, payload[field])
        if not existing:
            self.session.add(obj)
        await self.session.flush()
        return obj

    async def audit_citation(
        self,
        *,
        citation_id: str,
        record_key: str | None,
        act_no: int | None,
        provision: str | None,
        requested_date: str | None,
        gate: dict[str, Any],
        actor: str | None = None,
    ) -> LegalCitationAudit:
        row = LegalCitationAudit(
            citation_id=citation_id,
            record_key=record_key,
            act_no=act_no,
            provision=provision,
            requested_date=requested_date,
            citation_allowed=bool(gate.get("citationAllowed")),
            reasons=list(gate.get("reasons") or []),
            effective_status=gate.get("effectiveStatus"),
            source_timeline=gate.get("sourceTimeline") or {},
            system_timeline=gate.get("systemTimeline") or {},
            verification=gate.get("verification") or {},
            actor=actor,
        )
        self.session.add(row)
        await self.session.flush()
        return row

    async def check_and_audit(self, record: dict[str, Any], *, citation_id: str | None = None, provision: str | None = None, requested_date: str | None = None, actor: str | None = None) -> dict[str, Any]:
        gate = evaluate_citation_gate(record, requested_date=requested_date)
        cid = citation_id or f"cit-{uuid.uuid4()}"
        await self.audit_citation(
            citation_id=cid,
            record_key=record.get("id") or record.get("record_key"),
            act_no=record.get("actNo") or record.get("act_no"),
            provision=provision,
            requested_date=requested_date,
            gate=gate,
            actor=actor,
        )
        return {
            "citationId": cid,
            "actNo": record.get("actNo") or record.get("act_no"),
            "provision": provision,
            **gate,
        }
