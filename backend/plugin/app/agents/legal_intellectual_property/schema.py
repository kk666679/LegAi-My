from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianIntellectualPropertyExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-intellectual-property-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianIntellectualPropertyExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-intellectual-property-expert."""

    domain: str = "malaysian-intellectual-property-expert"
