from __future__ import annotations

from app.agents.base import Severity
from app.agents.domain.agent import DomainSkillAgent


class LegalPrivacyDomainAgent(DomainSkillAgent):
    """Malaysian legal domain specialist for PDPA, personal data protection, privacy compliance, and data subject rights."""

    agent_type = "legal-privacy-domain"
    skill_id = "legal-privacy-domain"
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium
