from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianHumanRightsExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-human-rights-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianHumanRightsExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-human-rights-expert."""

    domain: str = "malaysian-human-rights-expert"
