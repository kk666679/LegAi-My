# Re-export base agent types
from app.agents.base import Action, ActionSpace, AgentResult, LegalAgent, Severity

__all__ = ["LegalAgent", "Severity", "AgentResult", "Action", "ActionSpace"]