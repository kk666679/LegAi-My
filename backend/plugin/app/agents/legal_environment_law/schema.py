from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianEnvironmentalLawExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-environmental-law-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianEnvironmentalLawExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-environmental-law-expert."""

    domain: str = "malaysian-environmental-law-expert"
