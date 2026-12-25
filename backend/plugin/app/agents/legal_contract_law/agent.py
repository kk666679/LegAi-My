from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianContractLawExpertAgent(DomainSkillAgent):
    """Expert in Malaysian contract law – Contracts Act 1950, formation, vitiating factors, breach, and remedies."""

    agent_type = "malaysian-contract-law-expert"
    skill_id = "malaysian-contract-law-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
