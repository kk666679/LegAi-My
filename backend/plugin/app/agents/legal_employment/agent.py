from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianEmploymentExpertAgent(DomainSkillAgent):
    """Expert in Malaysian employment law – Employment Act 1955, Industrial Relations Act 1967, dismissal, retrenchment, and SOCSO/EPF."""

    agent_type = "malaysian-employment-expert"
    skill_id = "malaysian-employment-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
