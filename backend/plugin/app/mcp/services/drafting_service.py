from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.mcp.exceptions import UnverifiedAnswerError
from app.mcp.kb.citation_resolver import evaluate_citations, extract_citation_refs
from app.mcp.middleware.audit import AuditMiddleware
from app.mcp.schemas.drafting import DraftResponse
from app.mcp.schemas.research import CitationVerdict

# Citation verdict policy (deterministic, fail-closed for unknown citations):
# - verified: keep citation.
# - unverified: keep citation, mark status="unverified" and attach note/reasons.
# - unknown: remove citation and append warning.
# If all citations are unknown, refuse the draft.
# Any unknown or unverified citation requires human approval.
CITATION_POLICY = {
    "verified": "keep",
    "unverified": "keep_mark_unverified_requires_human_approval",
    "unknown": "remove_warn_requires_human_approval",
    "all_unknown": "refuse",
}


def _normalize_citation_input(value: Any) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str) and item.strip():
                refs.append({"citation": item.strip()})
            elif isinstance(item, dict):
                citation = str(item.get("citation") or item.get("source_id") or item.get("title") or "").strip()
                if citation:
                    refs.append({
                        "citation": citation,
                        "source_id": str(item.get("source_id")) if item.get("source_id") is not None else None,
                        "title": str(item.get("title")) if item.get("title") is not None else None,
                        "source_url": item.get("source_url") or item.get("sourceUrl"),
                    })
    elif isinstance(value, str) and value.strip():
        refs.append({"citation": value.strip()})
    return refs


class DraftingService:
    def __init__(self, audit: AuditMiddleware | None = None):
        self.audit = audit or AuditMiddleware()

    async def draft(
        self,
        *,
        instruction: str,
        document_type: str = "memo",
        matter_id: str | None = None,
        jurisdiction: str = "MY",
        citations: list[dict[str, Any]] | list[str] | str | None = None,
        actor_id: str | None = None,
        tenant_id: str | None = None,
    ) -> dict[str, Any]:
        # Fail-closed drafting: return structured draft scaffold; real LLM generation is routed through AgentService/RAG.
        draft_id = str(uuid4())
        refs = _normalize_citation_input(citations)
        refs.extend(extract_citation_refs(instruction))
        verdicts_raw = evaluate_citations(refs)
        verdicts = [CitationVerdict.model_validate(v) for v in verdicts_raw]

        warnings: list[str] = []
        kept_verdicts: list[CitationVerdict] = []
        for v in verdicts:
            if v.status == "verified":
                kept_verdicts.append(v)
            elif v.status == "unverified":
                kept_verdicts.append(v)
                warnings.append(f"Citation '{v.citation}' is unverified: {v.note or 'failed verification gate'}")
            else:
                warnings.append(f"Citation '{v.citation}' was removed because it is not in the verified catalog.")

        verified_count = sum(1 for v in verdicts if v.status == "verified")
        unverified_count = sum(1 for v in verdicts if v.status == "unverified")
        unknown_count = sum(1 for v in verdicts if v.status == "unknown")

        audit_payload = {
            "action": "drafting.citation_gate",
            "tenant_id": tenant_id or matter_id,
            "draft_id": draft_id,
            "query_id": draft_id,
            "total_citations": len(verdicts),
            "verified": verified_count,
            "unverified": unverified_count,
            "unknown": unknown_count,
            "warnings": warnings,
        }
        await self.audit.emit(
            tool="drafting.citation_gate",
            ok=unknown_count == 0,
            actor_id=actor_id,
            matter_id=matter_id,
            details=audit_payload,
        )

        if verdicts and unknown_count == len(verdicts):
            raise UnverifiedAnswerError(
                "All citations were unknown and removed; refusing to return an unsourced draft.",
                details=audit_payload,
            )

        if verified_count > 0 and unknown_count == 0 and unverified_count == 0:
            verification_status = "verified"
        else:
            verification_status = "draft_unverified"

        # Prompt requirement: unknown citations must force human approval.
        # Also require approval for unverified citations (fail-closed).
        requires_human_approval = (unknown_count > 0) or (unverified_count > 0)

        response = DraftResponse(
            draft_id=draft_id,
            draft_only=True,
            verification_status=verification_status,  # type: ignore[arg-type]
            document_type=document_type,
            jurisdiction=jurisdiction,
            matter_id=matter_id,
            instruction_received=instruction[:2000],
            outline=[
                "Facts / instructions",
                "Issues",
                "Applicable law (verify citations)",
                "Analysis",
                "Risks / open questions",
                "Recommended next steps",
            ],
            citations=kept_verdicts,
            citation_verdicts=kept_verdicts,
            warnings=warnings,
            requires_human_approval=requires_human_approval,
        )
        return response.model_dump(mode="json")
