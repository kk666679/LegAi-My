from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianProbateEstateExpertAgent(DomainSkillAgent):
    """Expert in Malaysian probate and estate administration – Probate and Administration Act 1959, Distribution Act 1958, small estates, and wills."""

    agent_type = "malaysian-probate-estate-expert"
    skill_id = "malaysian-probate-estate-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
