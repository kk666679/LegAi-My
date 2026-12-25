from __future__ import annotations

from typing import Any


class ComplianceService:
    async def check_hitl(self, *, domain: str, action: str, matter_id: str | None = None) -> dict[str, Any]:
        domain_l = domain.lower().strip()
        action_l = action.lower().strip()
        high_risk = any(x in domain_l for x in ["legal", "cyber", "privacy", "pdpa", "esg", "judiciary"]) or any(x in action_l for x in ["advice", "file", "certif", "block", "sentenc"])
        return {
            "draft_only": True,
            "matter_id": matter_id,
            "domain": domain,
            "action": action,
            "requires_human_review": True if high_risk else True,  # fail-closed default
            "basis": "Fail-closed compliance baseline",
            "control": "Qualified human review required before substantive/legal effect",
        }
