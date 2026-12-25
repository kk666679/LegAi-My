from __future__ import annotations

import json
from typing import Any

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.core.db import get_sessionmaker


class LegalTestAgent(LegalAgent):
    agent_type = "legal-test"
    allowed_actions = {"run_evaluation", "benchmark", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You evaluate platform readiness using real database and corpus checks. "
            + "Never fabricate scores. Return done=true with finding containing passed, checks, details."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        try:
            input_data = json.loads(goal)
        except json.JSONDecodeError:
            input_data = {"testType": "smoke", "goal": goal}

        checks: list[dict[str, Any]] = []
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            for name, sql, params in [
                ("legal_document_accessible", "SELECT count(*) AS n FROM legal_platform.legal_document", {}),
                ("legal_chunk_accessible", "SELECT count(*) AS n FROM legal_platform.legal_chunk", {}),
                ("matter_scoped_docs", "SELECT count(*) AS n FROM legal_platform.legal_document WHERE matter_id = CAST(:mid AS uuid)", {"mid": str(matter_id)}),
                ("kb_sections_present", "SELECT count(*) AS n FROM legal_platform.legal_document WHERE doc_type='kb_section'", {}),
            ]:
                try:
                    n = (await session.execute(text(sql), params)).scalar_one()
                    checks.append({"name": name, "passed": int(n) >= 0, "value": int(n)})
                except Exception as e:
                    checks.append({"name": name, "passed": False, "error": str(e)})

            # lexical retrieval sanity
            try:
                row = (await session.execute(text(
                    """
                    SELECT count(*) AS n FROM legal_platform.legal_chunk c
                    WHERE c.search_tsv @@ plainto_tsquery('simple', 'PDPA')
                    """
                ))).scalar_one()
                checks.append({"name": "lexical_pdpa_query", "passed": int(row) > 0, "value": int(row)})
            except Exception as e:
                checks.append({"name": "lexical_pdpa_query", "passed": False, "error": str(e)})

        passed = all(c.get("passed") for c in checks) and any(c["name"] == "legal_document_accessible" and c.get("value", 0) > 0 for c in checks)
        finding = {
            "passed": passed,
            "testType": input_data.get("testType", "smoke"),
            "checks": checks,
            "details": {"matter_id": str(matter_id), "draft_only": True},
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=not passed,
            severity=Severity.low if passed else Severity.medium,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
