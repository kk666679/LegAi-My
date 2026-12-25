from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianIntellectualPropertyExpertAgent(DomainSkillAgent):
    """Expert in Malaysian IP law – trademarks, patents, copyright, industrial designs, and MyIPO registration."""

    agent_type = "malaysian-intellectual-property-expert"
    skill_id = "malaysian-intellectual-property-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
