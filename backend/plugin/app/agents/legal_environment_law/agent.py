from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianEnvironmentalLawExpertAgent(DomainSkillAgent):
    """Expert in Malaysian environmental law – EQA 1974, EIA, pollution control, scheduled waste, and enforcement."""

    agent_type = "malaysian-environmental-law-expert"
    skill_id = "malaysian-environmental-law-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
