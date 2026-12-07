from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_draft.schema import LegalDraftInput
from app.agents.legal_draft.templates import AFFIDAVIT_TEMPLATE, WRIT_TEMPLATE


class LegalDraftAgent(LegalAgent):
    agent_type = "legal-draft"
    allowed_actions = {"pg_hybrid_search", "kb_search", "search_statutes", "lookup_citation", "fetch_source_paragraph", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You generate draft legal documents grounded in retrieved authorities. "
            + "Do not fabricate citations. Mark output draft_only and require human review."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        try:
            input_data = json.loads(goal)
        except json.JSONDecodeError:
            input_data = {"docType": "WRIT", "parties": {"plaintiff": "Unknown", "defendant": "Unknown", "court": "High Court of Malaya"}, "facts": goal}
        input_model = LegalDraftInput(**input_data)

        doc_type = input_model.docType.value
        parties = input_model.parties
        facts = input_model.facts
        relief_sought = input_model.reliefSought or "As the Court deems fit."
        requested_citations = input_model.citations or []
        format_type = input_model.format.value

        # Ground draft in real DB records only.
        grounded: list[dict[str, Any]] = []
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            if requested_citations:
                for cit in requested_citations[:10]:
                    rows = (await session.execute(text(
                        """
                        SELECT id, source_id, citation, title, jurisdiction, in_force, meta
                        FROM legal_platform.legal_document
                        WHERE citation = :c OR source_id = :c
                        ORDER BY id DESC LIMIT 3
                        """
                    ), {"c": cit})).mappings().all()
                    for r in rows:
                        grounded.append(dict(r))
            if not grounded:
                rows = (await session.execute(text(
                    """
                    SELECT d.id, d.source_id, d.citation, d.title, d.jurisdiction, d.in_force, d.meta
                    FROM legal_platform.legal_chunk c
                    JOIN legal_platform.legal_document d ON d.id=c.document_id
                    WHERE c.search_tsv @@ plainto_tsquery('simple', :q)
                    ORDER BY ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) DESC
                    LIMIT 5
                    """
                ), {"q": facts[:500] or doc_type})).mappings().all()
                grounded.extend(dict(r) for r in rows)

        citation_lines = []
        for g in grounded:
            label = g.get("citation") or g.get("source_id") or f"doc:{g.get('id')}"
            status = (g.get("meta") or {}).get("verification_status", "draft_unverified")
            citation_lines.append(f"- {label} [{status}]")

        template = WRIT_TEMPLATE if doc_type == "WRIT" else AFFIDAVIT_TEMPLATE
        document = template.format(
            court=parties.court,
            caseNumber=parties.caseNumber or "Pending",
            plaintiff=parties.plaintiff,
            defendant=parties.defendant,
            deponent=parties.plaintiff,
            address="[Address - to be completed by lawyer]",
            location=parties.court,
            facts=facts,
            reliefSought=relief_sought,
            citations="\n".join(citation_lines) if citation_lines else "No verified authorities retrieved; lawyer must supply authorities.",
            date=datetime.now(UTC).strftime("%d %B %Y"),
        )

        finding = {
            "jobId": f"draft-{run_id}",
            "document": document,
            "status": "draft",
            "citationsValidated": False,
            "groundedAuthorities": citation_lines,
            "format": format_type,
            "draft_only": True,
            "requires_lawyer_review": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[{"source_id": g.get("source_id"), "citation": g.get("citation")} for g in grounded if g.get("source_id") or g.get("citation")],
            needs_human_review=True,
            severity=Severity.medium,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )


def get_sessionmaker():
    from app.core.db import get_sessionmaker as _gsm
    return _gsm()
