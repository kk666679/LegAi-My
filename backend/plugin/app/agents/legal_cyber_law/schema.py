from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianCyberLawExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-cyber-law-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianCyberLawExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-cyber-law-expert."""

    domain: str = "malaysian-cyber-law-expert"
