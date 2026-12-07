from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class LegalTortLawAgent(DomainSkillAgent):
    """Malaysian legal domain specialist skill for legal-tort-law."""

    agent_type = "legal-tort-law"
    skill_id = "legal-tort-law"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
