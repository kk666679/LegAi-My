from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianAdrExpertAgent(DomainSkillAgent):
    """Expert in Malaysian alternative dispute resolution – arbitration (Arbitration Act 2005), mediation (Mediation Act 2012, court-connected mediation), adjudication (CIPAA 2012), and domain dispute resolution (MYNIC)."""

    agent_type = "malaysian-adr-expert"
    skill_id = "malaysian-adr-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
