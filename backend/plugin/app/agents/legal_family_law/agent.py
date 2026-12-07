from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianFamilyLawExpertAgent(DomainSkillAgent):
    """Expert in Malaysian family law – LRA 1976, divorce, custody, maintenance, matrimonial assets, and adoption."""

    agent_type = "malaysian-family-law-expert"
    skill_id = "malaysian-family-law-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
