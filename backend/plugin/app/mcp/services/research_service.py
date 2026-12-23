from __future__ import annotations

from typing import Any

from sqlalchemy import text

from app.core.db import get_sessionmaker
from app.mcp.exceptions import UnverifiedAnswerError
from app.mcp.kb.citation_resolver import evaluate_citations
from app.mcp.middleware.audit import AuditMiddleware
from app.mcp.schemas.research import CitationVerdict, ResearchResponse, ResearchResult

# Citation verdict policy (deterministic, fail-closed for unknown citations):
# - verified: keep citation.
# - unverified: keep citation, mark status="unverified" and attach note/reasons.
# - unknown: remove citation and append warning.
# If all citations are unknown, refuse the answer with UnverifiedAnswerError.
CITATION_POLICY = {
    "verified": "keep",
    "unverified": "keep_mark_unverified",
    "unknown": "remove_and_warn",
    "all_unknown": "refuse",
}


def _citation_ref_from_row(row: dict[str, Any]) -> dict[str, Any] | None:
    citation = row.get("citation") or row.get("source_id")
    if not citation:
        return None
    return {
        "citation": str(citation),
        "source_id": str(row.get("source_id")) if row.get("source_id") is not None else None,
        "title": str(row.get("title")) if row.get("title") is not None else None,
        "source_url": row.get("source_url") or row.get("sourceUrl"),
    }


class ResearchService:
    def __init__(self, audit: AuditMiddleware | None = None):
        self.audit = audit or AuditMiddleware()

    async def search(
        self,
        *,
        query: str,
        matter_id: str | None = None,
        jurisdiction: str = "MY",
        limit: int = 10,
        actor_id: str | None = None,
        tenant_id: str | None = None,
    ) -> dict[str, Any]:
        sm = get_sessionmaker()
        async with sm() as session:
            if matter_id:
                await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id})
            rows = (await session.execute(text("""
                SELECT c.id, c.document_id, c.content, d.source_id, d.citation, d.title,
                       ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) AS score
                FROM legal_platform.legal_chunk c
                JOIN legal_platform.legal_document d ON d.id=c.document_id
                WHERE (:jurisdiction IS NULL OR c.jurisdiction=:jurisdiction)
                  AND c.search_tsv @@ plainto_tsquery('simple', :q)
                ORDER BY score DESC LIMIT :limit
            """), {"q": query, "jurisdiction": jurisdiction, "limit": max(1, min(limit, 50))})).mappings().all()

        row_dicts = [dict(r) for r in rows]
        refs = [ref for ref in (_citation_ref_from_row(r) for r in row_dicts) if ref]
        verdicts_raw = evaluate_citations(refs)
        verdicts = [CitationVerdict.model_validate(v) for v in verdicts_raw]

        warnings: list[str] = []
        kept_verdicts: list[CitationVerdict] = []
        unknown_citations: set[str] = set()
        for v in verdicts:
            if v.status == "verified":
                kept_verdicts.append(v)
            elif v.status == "unverified":
                kept_verdicts.append(v)
                warnings.append(
                    f"Citation '{v.citation}' is unverified: {v.note or 'failed verification gate'}"
                )
            else:
                unknown_citations.add(v.citation)
                warnings.append(f"Citation '{v.citation}' was removed because it is not in the verified catalog.")

        filtered_rows: list[dict[str, Any]] = []
        for row in row_dicts:
            citation = str(row.get("citation") or row.get("source_id") or "")
            if citation and citation in unknown_citations:
                continue
            filtered_rows.append(row)

        verified_count = sum(1 for v in verdicts if v.status == "verified")
        unverified_count = sum(1 for v in verdicts if v.status == "unverified")
        unknown_count = sum(1 for v in verdicts if v.status == "unknown")

        await self.audit.emit(
            tool="research.citation_gate",
            ok=unknown_count == 0,
            actor_id=actor_id,
            matter_id=matter_id,
            details={
                "action": "research.citation_gate",
                "tenant_id": tenant_id or matter_id,
                "query": query,
                "total_citations": len(verdicts),
                "verified": verified_count,
                "unverified": unverified_count,
                "unknown": unknown_count,
                "warnings": warnings,
            },
        )

        if verdicts and unknown_count == len(verdicts):
            raise UnverifiedAnswerError(
                "All citations were unknown and removed; refusing to return an unsourced answer.",
                details={
                    "query": query,
                    "total_citations": len(verdicts),
                    "verified": verified_count,
                    "unverified": unverified_count,
                    "unknown": unknown_count,
                    "warnings": warnings,
                },
            )

        if verified_count > 0 and unknown_count == 0 and unverified_count == 0:
            verification_status = "verified"
        elif verdicts and unknown_count == len(verdicts):
            verification_status = "refused_unverified"
        else:
            verification_status = "draft_unverified"

        response = ResearchResponse(
            query=query,
            results=[ResearchResult.model_validate(r) for r in filtered_rows],
            count=len(filtered_rows),
            draft_only=True,
            citations=kept_verdicts,
            warnings=warnings,
            verification_status=verification_status,  # type: ignore[arg-type]
            requires_human_approval=unverified_count > 0,
        )
        return response.model_dump(mode="json")
