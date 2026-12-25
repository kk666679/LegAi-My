from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianCriminalProcedureExpertAgent(DomainSkillAgent):
    """Expert in Malaysian criminal procedure – CPC, arrest, bail, charge, trial, sentencing, appeals, and legal aid."""

    agent_type = "malaysian-criminal-procedure-expert"
    skill_id = "malaysian-criminal-procedure-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
