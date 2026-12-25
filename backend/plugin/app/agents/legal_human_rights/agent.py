from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianHumanRightsExpertAgent(DomainSkillAgent):
    """Malaysian legal domain specialist skill for malaysian-human-rights-expert."""

    agent_type = "malaysian-human-rights-expert"
    skill_id = "malaysian-human-rights-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
