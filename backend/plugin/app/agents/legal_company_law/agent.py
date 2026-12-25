from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianCompanyLawExpertAgent(DomainSkillAgent):
    """Expert in Malaysian company law – Companies Act 2016, SSM compliance, directors' duties, share capital, and winding up."""

    agent_type = "malaysian-company-law-expert"
    skill_id = "malaysian-company-law-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
