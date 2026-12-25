from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianLegalEthicsExpertAgent(DomainSkillAgent):
    """Expert in Malaysian legal ethics – LPA 1976, PPER, SAR 1990, conflict of interest, and disciplinary process."""

    agent_type = "malaysian-legal-ethics-expert"
    skill_id = "malaysian-legal-ethics-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
