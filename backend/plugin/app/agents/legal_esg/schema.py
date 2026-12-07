from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianEsgExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-esg-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianEsgExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-esg-expert."""

    domain: str = "malaysian-esg-expert"
