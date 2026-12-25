from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianEmploymentExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-employment-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianEmploymentExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-employment-expert."""

    domain: str = "malaysian-employment-expert"
