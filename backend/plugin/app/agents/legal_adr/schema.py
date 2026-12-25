from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianAdrExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-adr-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianAdrExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-adr-expert."""

    domain: str = "malaysian-adr-expert"
