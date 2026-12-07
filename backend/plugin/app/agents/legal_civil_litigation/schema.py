from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianCivilLitigationExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-civil-litigation-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianCivilLitigationExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-civil-litigation-expert."""

    domain: str = "malaysian-civil-litigation-expert"
