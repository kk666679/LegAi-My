from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.core.db import get_sessionmaker
from app.services.audit import append_audit_event


class LegalAuditAgent(LegalAgent):
    agent_type = "legal-audit"
    allowed_actions = {"legal_hold", "forget_user", "audit_log", "report_finding"}
    escalate_at_severity = Severity.high

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You manage legal holds and audit trails. Persist actions as audit events. "
            + "When done, return done=true with finding containing success, message, timestamp, audit_event_id."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        try:
            input_data = json.loads(goal)
        except json.JSONDecodeError:
            input_data = {"action": "audit_log", "detail": goal}
        action = input_data.get("action", "audit_log")
        timestamp = datetime.now(UTC).isoformat()

        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            payload = {**input_data, "timestamp": timestamp, "draft_only": True}
            event = await append_audit_event(
                session,
                event_type=f"legal_audit.{action}",
                actor_id=str(input_data.get("actor_id") or input_data.get("userId") or "system"),
                matter_id=matter_id,
                run_id=run_id,
                payload=payload,
            )
            await session.commit()
            finding = {
                "success": True,
                "action": action,
                "message": f"Audit action '{action}' recorded",
                "timestamp": timestamp,
                "audit_event_id": str(event.id),
                "draft_only": True,
            }

        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=action in {"legal_hold", "forget_user"},
            severity=Severity.medium if action in {"legal_hold", "forget_user"} else Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
