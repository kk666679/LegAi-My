from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianEsgExpertAgent(DomainSkillAgent):
    """Malaysian legal domain specialist skill for malaysian-esg-expert."""

    agent_type = "malaysian-esg-expert"
    skill_id = "malaysian-esg-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
