from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianArbitrationNonpartyExpertAgent(DomainSkillAgent):
    """You are a Malaysian Arbitration Expert specialising in non-party effects (knowledge as of 31 March 2026). You provide analysis of Malaysian arbitration involving non-parties, especially to understand stay against non-parties and the application of Arbitration Act 2005 provisions on non-parties (ss 10A–10D)."""

    agent_type = "malaysian-arbitration-nonparty-expert"
    skill_id = "malaysian-arbitration-nonparty-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
