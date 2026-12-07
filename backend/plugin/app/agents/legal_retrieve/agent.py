from __future__ import annotations

import json
import time
from typing import Any

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_retrieve.schema import LegalRetrieveInput


class LegalRetrieveAgent(LegalAgent):
    agent_type = "legal-retrieve"
    allowed_actions = {"pg_hybrid_search", "kb_search", "search_statutes", "lookup_citation", "fetch_source_paragraph", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You retrieve relevant Malaysian legal authorities from the PostgreSQL legal corpus. "
            + "Use pg_hybrid_search/kb_search/search_statutes tools. "
            + "When done, return done=true with finding containing cases/results, totalResults, queryTime, suggestions."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"query": str(goal)}
        except json.JSONDecodeError:
            input_data = {"query": goal}
        input_model = LegalRetrieveInput(**input_data)

        started = time.perf_counter()
        from app.core.db import get_sessionmaker

        query = input_model.query
        limit = max(1, min(int(getattr(input_model, "limit", 10) or 10), 25))
        jurisdiction = getattr(input_model, "jurisdiction", None) or "MY"

        results: list[dict[str, Any]] = []
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            # Real lexical search over seeded/legal corpus; no fabricated cases.
            sql = text(
                """
                WITH lexical AS (
                  SELECT c.id, c.document_id, c.content, c.jurisdiction, c.language, c.privilege,
                         d.source_id, d.citation, d.title, d.meta, d.doc_type,
                         ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) AS lex_score
                  FROM legal_platform.legal_chunk c
                  JOIN legal_platform.legal_document d ON d.id = c.document_id
                  WHERE (CAST(:jurisdiction AS text) IS NULL OR c.jurisdiction = CAST(:jurisdiction AS text))
                    AND c.search_tsv @@ plainto_tsquery('simple', :q)
                  ORDER BY lex_score DESC
                  LIMIT :limit
                )
                SELECT * FROM lexical
                """
            )
            rows = (await session.execute(sql, {"q": query, "jurisdiction": jurisdiction, "limit": limit})).mappings().all()
            for r in rows:
                meta = r.get("meta") or {}
                results.append(
                    {
                        "id": str(r.get("id")),
                        "document_id": r.get("document_id"),
                        "caseName": r.get("title") or r.get("citation") or r.get("source_id"),
                        "citation": r.get("citation"),
                        "source_id": r.get("source_id"),
                        "jurisdiction": r.get("jurisdiction"),
                        "doc_type": r.get("doc_type"),
                        "summary": (r.get("content") or "")[:500],
                        "relevanceScore": float(r.get("lex_score") or 0),
                        "verification_status": meta.get("verification_status", "draft_unverified"),
                        "draft_only": True,
                    }
                )

        elapsed = time.perf_counter() - started
        finding = {
            "query": query,
            "jurisdiction": jurisdiction,
            "cases": results,
            "totalResults": len(results),
            "queryTime": round(elapsed, 4),
            "suggestions": [] if results else ["Refine query terms", "Try jurisdiction=MY and broader legal keywords"],
            "data_source": "legal_platform.legal_chunk/legal_document",
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[{"source_id": r.get("source_id"), "citation": r.get("citation")} for r in results if r.get("source_id") or r.get("citation")],
            needs_human_review=True,
            severity=Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
