from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianArbitrationNonpartyExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-arbitration-nonparty-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianArbitrationNonpartyExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-arbitration-nonparty-expert."""

    domain: str = "malaysian-arbitration-nonparty-expert"
