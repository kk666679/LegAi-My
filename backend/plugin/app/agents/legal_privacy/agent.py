from __future__ import annotations

import json
import re
from datetime import UTC, datetime

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_privacy.schema import LegalPrivacyInput, PrivacyAction
from app.core.db import get_sessionmaker
from app.services.audit import append_audit_event


class LegalPrivacyAgent(LegalAgent):
    agent_type = "legal-privacy"
    allowed_actions = {"detect_pii", "redact_pii", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " Detect and redact PII before further processing. Record audit event."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        from typing import Any

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"text": str(goal), "action": "both"}
        except json.JSONDecodeError:
            input_data = {"text": goal, "action": "both"}
        input_model = LegalPrivacyInput(**input_data)

        patterns = {
            "ic": re.compile(r"\b\d{6}-\d{2}-\d{4}\b"),
            "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
            "phone": re.compile(r"\b(?:\+?6?0|0)[0-9\- ]{8,12}\b"),
        }
        detected = [k for k, p in patterns.items() if p.search(input_model.text)]
        has_pii = bool(detected)
        redacted = input_model.text
        if input_model.action in (PrivacyAction.REDACT, PrivacyAction.BOTH):
            redacted = patterns["ic"].sub("[REDACTED_IC]", redacted)
            redacted = patterns["email"].sub("[REDACTED_EMAIL]", redacted)
            redacted = patterns["phone"].sub("[REDACTED_PHONE]", redacted)

        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            await append_audit_event(
                session,
                event_type="privacy.scan",
                actor_id="legal-privacy-agent",
                matter_id=matter_id,
                run_id=run_id,
                payload={"detected_types": detected, "has_pii": has_pii, "action": str(input_model.action)},
            )
            await session.commit()

        finding = {
            "hasPII": has_pii,
            "detectedTypes": detected,
            "redactedText": redacted if input_model.action != PrivacyAction.DETECT else None,
            "timestamp": datetime.now(UTC).isoformat(),
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=has_pii,
            severity=Severity.medium if has_pii else Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
