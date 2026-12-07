from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class MalaysianEvidenceLawExpertAgent(DomainSkillAgent):
    """Expert in Malaysian evidence law – Evidence Act 1950, burden of proof, admissibility, hearsay, character evidence, opinion evidence, documentary evidence, and presumptions."""

    agent_type = "malaysian-evidence-law-expert"
    skill_id = "malaysian-evidence-law-expert"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
