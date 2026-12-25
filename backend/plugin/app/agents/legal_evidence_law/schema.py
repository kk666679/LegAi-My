from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianEvidenceLawExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-evidence-law-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianEvidenceLawExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-evidence-law-expert."""

    domain: str = "malaysian-evidence-law-expert"
