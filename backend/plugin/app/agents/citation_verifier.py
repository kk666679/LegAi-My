from __future__ import annotations

import uuid

from app.agents.base import LegalAgent, Severity


class CitationVerifier(LegalAgent):
    agent_type = "citation_verifier"
    default_model_role = "small"
    allowed_actions = {
        "lookup_citation",
        "fetch_source_paragraph",
        "compare_holding_to_claim",
        "report_finding",
    }
    escalate_at_severity = Severity.medium

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You verify citations. For each claim, determine exists, on_point, in_force, and hallucinated. "
            + "Use tools. When done, return done=true and include a finding with fields: "
            + "citation, claim, valid, on_point, in_force, hallucinated, severity, source_excerpt."
        )

    async def verify(self, *, matter_id: uuid.UUID, claim: str, citation: str, run_id: uuid.UUID) -> dict:
        result = await self.run(
            matter_id=matter_id,
            goal=(
                f"Verify citation '{citation}' supports claim '{claim}'. "
                "Return a structured verdict and mark hallucinated=true if not found."
            ),
            run_id=run_id,
        )
        if result.findings:
            return result.findings[0]
        return {
            "citation": citation,
            "claim": claim,
            "valid": False,
            "on_point": False,
            "in_force": None,
            "hallucinated": True,
            "severity": "high",
        }
