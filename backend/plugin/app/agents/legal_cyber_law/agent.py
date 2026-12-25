from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianCyberLawExpertAgent(DomainSkillAgent):
    """Expert in Malaysian cyber and digital law – PDPA 2010, Computer Crimes Act 1997, CMA 1998, and electronic contracts."""

    agent_type = "malaysian-cyber-law-expert"
    skill_id = "malaysian-cyber-law-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
