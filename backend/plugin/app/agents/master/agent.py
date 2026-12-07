from __future__ import annotations

import json

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.master.schema import MasterInput
from app.agents.registry import get_available_agent_types
from app.core.db import get_sessionmaker


class MasterAgent(LegalAgent):
    agent_type = "master"
    allowed_actions = {"route_request", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You route requests to available specialized agents. Do not execute tools or fabricate results."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        from typing import Any

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"message": str(goal)}
        except json.JSONDecodeError:
            input_data = {"message": goal}
        input_model = MasterInput(**input_data)
        message = input_model.message
        lower = message.lower()

        available = set(get_available_agent_types())
        route = "legal-retrieve"
        if any(k in lower for k in ["draft", "writ", "affidavit"]):
            route = "legal-draft"
        elif any(k in lower for k in ["validate", "citation", "overruled"]):
            route = "legal-validate"
        elif any(k in lower for k in ["debate", "argue", "moot"]):
            route = "legal-debate"
        elif any(k in lower for k in ["privacy", "pii", "redact", "pdpa"]):
            route = "legal-privacy"
        elif any(k in lower for k in ["audit", "hold", "forget"]):
            route = "legal-audit"
        elif any(k in lower for k in ["index", "upload", "ingest"]):
            route = "legal-index"
        elif any(k in lower for k in ["test", "evaluate", "benchmark"]):
            route = "legal-test"
        elif any(k in lower for k in ["monitor", "trend", "alert"]):
            route = "legal-monitor"
        elif any(k in lower for k in ["orchestrate", "full", "complete"]):
            route = "legal-orchestrate"
        elif any(k in lower for k in ["analy", "opinion", "probability", "risk"]):
            route = "legal-analyse"
        if route not in available and available:
            route = "legal-retrieve" if "legal-retrieve" in available else sorted(available)[0]

        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            exists = (await session.execute(text("SELECT 1 FROM legal_platform.matters WHERE id=CAST(:mid AS uuid)"), {"mid": str(matter_id)})).first() is not None

        finding = {
            "agentRouted": route,
            "availableAgents": sorted(available),
            "response": {
                "message": f"Request routed to {route}.",
                "nextAction": f"Execute {route} through AgentService for DB-backed run persistence.",
                "matterExists": exists,
            },
            "reasoningChain": [f"Keyword routing selected {route}", "No tools executed; routing decision only"],
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=False,
            severity=Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
