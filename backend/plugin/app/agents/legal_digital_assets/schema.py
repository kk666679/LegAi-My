from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianDigitalAssetsExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-digital-assets-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianDigitalAssetsExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-digital-assets-expert."""

    domain: str = "malaysian-digital-assets-expert"
