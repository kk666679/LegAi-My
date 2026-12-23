from __future__ import annotations

import json
from typing import Any

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.contract_review.schema import ContractReviewInput


class ContractReviewAgent(LegalAgent):
    agent_type = "legal-contract-review"
    allowed_actions = { { "lookup_citation" } }
    escalate_at_severity = Severity.medium
    default_model_role = "large"

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You are a ContractReview specialist. Execute only lookup_citation."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        # 1) Parse/validate input (Pydantic). Accept JSON goal or raw text.
        try:
            parsed = json.loads(goal)
            input_data: dict[str, Any] = parsed if isinstance(parsed, dict) else {"query": str(goal)}
        except json.JSONDecodeError:
            input_data = {"query": goal}
        input_model = ContractReviewInput(**input_data)

        # 2) Matter/tenant isolation (RLS). Never cross client/matter boundaries.
        from app.core.db import get_sessionmaker

        findings: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})

            # 3) Execute ONLY allowed actions / DB queries. No fabricated authorities.
            # TODO: implement grounded logic; if no evidence, return gaps (not fabrication).
            finding = {
                "agent": self.agent_type,
                "input": input_model.model_dump(),
                "result": None,
                "gaps": ["Not implemented"],
                "draft_only": True,
                "requires_lawyer_review": True,
            }
            findings.append(finding)

        # 4) Return contract.
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=findings,
            citations=citations,
            needs_human_review=True,
            severity=Severity.medium,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
