from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianProbateEstateExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-probate-estate-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianProbateEstateExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-probate-estate-expert."""

    domain: str = "malaysian-probate-estate-expert"
