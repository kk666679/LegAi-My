from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianCivilLitigationExpertAgent(DomainSkillAgent):
    """Expert in Malaysian civil litigation – Rules of Court 2012, pleadings, interlocutory applications, e-Court, appeals, and enforcement."""

    agent_type = "malaysian-civil-litigation-expert"
    skill_id = "malaysian-civil-litigation-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
