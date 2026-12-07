from __future__ import annotations

import json

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_debate.schema import Argument, ArgumentStrength, LegalDebateInput
from app.core.db import get_sessionmaker


class LegalDebateAgent(LegalAgent):
    agent_type = "legal-debate"
    allowed_actions = {"pg_hybrid_search", "kb_search", "lookup_citation", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " Generate balanced draft arguments grounded in retrieved authorities. "
            + "Do not fabricate case law; cite only retrieved records."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        from typing import Any

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"analysis": str(goal)}
        except json.JSONDecodeError:
            input_data = {"analysis": goal}
        input_model = LegalDebateInput(**input_data)
        q = (input_model.analysis or goal)[:500]

        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            rows = (await session.execute(text(
                """
                SELECT d.id, d.title, d.citation, d.source_id, d.meta, ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) AS score
                FROM legal_platform.legal_chunk c
                JOIN legal_platform.legal_document d ON d.id=c.document_id
                WHERE c.search_tsv @@ plainto_tsquery('simple', :q)
                ORDER BY score DESC LIMIT 6
                """
            ), {"q": q})).mappings().all()

        authorities = []
        for r in rows:
            label = r.get("citation") or r.get("source_id") or r.get("title")
            if label:
                authorities.append(str(label))
        authorities = list(dict.fromkeys(authorities))

        plaintiff = [Argument(point="Position A should be evaluated against retrieved authorities", supportingAuthorities=authorities[:3], strength=ArgumentStrength.MODERATE if authorities else ArgumentStrength.WEAK).model_dump()]
        defendant = [Argument(point="Position B should be evaluated against retrieved authorities and evidentiary gaps", supportingAuthorities=authorities[3:6], strength=ArgumentStrength.MODERATE if len(authorities) > 3 else ArgumentStrength.WEAK).model_dump()]
        finding = {
            "plaintiffArguments": plaintiff,
            "defendantArguments": defendant,
            "likelyOutcome": "Undetermined - requires lawyer review; draft grounded on retrieved corpus only.",
            "keyCases": authorities,
            "retrieval_count": len(rows),
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[{"citation": a} for a in authorities],
            needs_human_review=True,
            severity=Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
