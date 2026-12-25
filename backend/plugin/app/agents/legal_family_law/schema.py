from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianFamilyLawExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-family-law-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianFamilyLawExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-family-law-expert."""

    domain: str = "malaysian-family-law-expert"
