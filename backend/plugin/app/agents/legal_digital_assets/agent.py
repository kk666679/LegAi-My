from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianDigitalAssetsExpertAgent(DomainSkillAgent):
    """Malaysian legal domain specialist skill for malaysian-digital-assets-expert."""

    agent_type = "malaysian-digital-assets-expert"
    skill_id = "malaysian-digital-assets-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
