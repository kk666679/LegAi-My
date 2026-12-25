from __future__ import annotations

import json
import re

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_validate.schema import (
    CitationResult,
    CitationStatus,
    LegalValidateInput,
    Summary,
)


class LegalValidateAgent(LegalAgent):
    agent_type = "legal-validate"
    allowed_actions = {"lookup_citation", "pg_statute_currency", "fetch_source_paragraph", "compare_holding_to_claim", "report_finding"}
    escalate_at_severity = Severity.medium

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You validate citations against the PostgreSQL legal corpus. "
            + "Do not mark citations valid unless found in corpus with supporting metadata. "
            + "When done, return done=true with finding containing valid, hasOverruled, citations, summary."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        try:
            input_data = json.loads(goal)
        except json.JSONDecodeError:
            input_data = {"citations": [goal] if goal else []}
        input_model = LegalValidateInput(**input_data)

        results: list[CitationResult] = []
        from app.core.db import get_sessionmaker
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            for c in input_model.citations:
                row = (await session.execute(text(
                    """
                    SELECT id, source_id, citation, title, in_force, privilege, meta
                    FROM legal_platform.legal_document
                    WHERE citation = :c OR source_id = :c
                    ORDER BY id DESC LIMIT 1
                    """
                ), {"c": c})).mappings().first()
                if not row:
                    # attempt loose match by normalized citation text in body/title/citation fields
                    row = (await session.execute(text(
                        """
                        SELECT id, source_id, citation, title, in_force, privilege, meta
                        FROM legal_platform.legal_document
                        WHERE citation ILIKE :like OR title ILIKE :like OR source_id ILIKE :like
                        ORDER BY id DESC LIMIT 1
                        """
                    ), {"like": f"%{c}%"})).mappings().first()

                if row:
                    in_force = bool(row.get("in_force", True))
                    status = CitationStatus.VALID if in_force else CitationStatus.OVERRULED
                    case_name = row.get("title") or (row.get("citation") or c)
                    year_match = re.search(r"\[(\d{4})\]|\((\d{4})\)", row.get("citation") or c)
                    year = int(year_match.group(1) or year_match.group(2)) if year_match else 0
                    results.append(CitationResult(citation=c, status=status, caseName=str(case_name), year=year))
                else:
                    year_match = re.search(r"\[(\d{4})\]|\((\d{4})\)", c)
                    year = int(year_match.group(1) or year_match.group(2)) if year_match else 0
                    case_name = c.split("[")[0].strip() if "[" in c else c
                    results.append(CitationResult(citation=c, status=CitationStatus.WARNING, caseName=case_name, year=year))

        overruled_count = sum(1 for r in results if r.status == CitationStatus.OVERRULED)
        warning_count = sum(1 for r in results if r.status == CitationStatus.WARNING)
        valid_count = sum(1 for r in results if r.status == CitationStatus.VALID)
        finding = {
            "valid": overruled_count == 0 and warning_count == 0,
            "hasOverruled": overruled_count > 0,
            "citations": [r.model_dump() for r in results],
            "summary": Summary(total=len(results), valid=valid_count, overruled=overruled_count, warning=warning_count).model_dump(),
            "draft_only": True,
            "verification_basis": "legal_platform.legal_document lookup; no external authority verification performed",
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[{"citation": r.citation} for r in results],
            needs_human_review=True,
            severity=Severity.high if (overruled_count > 0 or warning_count > 0) else Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
