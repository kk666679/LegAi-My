from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.core.db import get_sessionmaker


class LegalMonitorAgent(LegalAgent):
    agent_type = "legal-monitor"
    allowed_actions = {"subscribe", "detect_trend", "send_alert", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You monitor matter/document/run state from PostgreSQL. "
            + "Do not fabricate trends; report observed DB metrics only."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        try:
            input_data = json.loads(goal)
        except json.JSONDecodeError:
            input_data = {"action": "status", "goal": goal}
        action = input_data.get("action", "status")

        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            doc_count = (await session.execute(text("SELECT count(*) FROM legal_platform.document_records WHERE matter_id=CAST(:mid AS uuid)"), {"mid": str(matter_id)})).scalar_one()
            run_count = (await session.execute(text("SELECT count(*) FROM legal_platform.agent_runs WHERE matter_id=CAST(:mid AS uuid)"), {"mid": str(matter_id)})).scalar_one()
            failed_runs = (await session.execute(text("SELECT count(*) FROM legal_platform.agent_runs WHERE matter_id=CAST(:mid AS uuid) AND status='failed'"), {"mid": str(matter_id)})).scalar_one()
            latest_docs = (await session.execute(text(
                """
                SELECT id::text, filename, doc_type, created_at
                FROM legal_platform.document_records
                WHERE matter_id=CAST(:mid AS uuid)
                ORDER BY created_at DESC LIMIT 5
                """
            ), {"mid": str(matter_id)})).mappings().all()

        finding = {
            "action": action,
            "matter_id": str(matter_id),
            "observed_at": datetime.now(UTC).isoformat(),
            "metrics": {
                "document_records": int(doc_count),
                "agent_runs": int(run_count),
                "failed_agent_runs": int(failed_runs),
            },
            "recent_documents": [dict(r) for r in latest_docs],
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=int(failed_runs) > 0,
            severity=Severity.medium if int(failed_runs) > 0 else Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
