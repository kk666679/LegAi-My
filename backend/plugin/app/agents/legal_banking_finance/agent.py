from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianBankingFinanceExpertAgent(DomainSkillAgent):
    """Expert in Malaysian banking and finance law – FSA 2013, IFSA 2013, security documentation, and BNM guidelines."""

    agent_type = "malaysian-banking-finance-expert"
    skill_id = "malaysian-banking-finance-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
