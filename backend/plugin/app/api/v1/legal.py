from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import current_user
from app.services.legal_provenance import LegalProvenanceService, evaluate_citation_gate

router = APIRouter(prefix="/v1/legal", tags=["legal"])


@router.post("/citation-check")
async def citation_check(
    body: dict,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    """Evaluate a normalized legal record against the citation gate and persist audit."""
    record = body.get("record") or body
    provision = body.get("provision")
    requested_date = body.get("requestedDate") or body.get("requested_date")
    citation_id = body.get("citationId") or body.get("citation_id")
    actor = user.get("email") or user.get("id")
    svc = LegalProvenanceService(session)
    result = await svc.check_and_audit(
        record,
        citation_id=citation_id,
        provision=provision,
        requested_date=requested_date,
        actor=str(actor) if actor else None,
    )
    await session.commit()
    return {"ok": True, "data": result}


@router.get("/citation-audits/{citation_id}")
async def get_citation_audit(
    citation_id: str,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models.legal_provenance import LegalCitationAudit

    rows = (await session.execute(
        select(LegalCitationAudit).where(LegalCitationAudit.citation_id == citation_id).order_by(LegalCitationAudit.created_at.desc())
    )).scalars().all()
    return {
        "ok": True,
        "data": [
            {
                "citationId": r.citation_id,
                "recordKey": r.record_key,
                "actNo": r.act_no,
                "provision": r.provision,
                "requestedDate": r.requested_date,
                "citationAllowed": r.citation_allowed,
                "reasons": r.reasons,
                "effectiveStatus": r.effective_status,
                "sourceTimeline": r.source_timeline,
                "systemTimeline": r.system_timeline,
                "verification": r.verification,
                "actor": r.actor,
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }
