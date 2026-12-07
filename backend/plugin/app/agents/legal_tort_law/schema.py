from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class LegalTortLawInput(BaseDomainInputSchema):
    """Input schema for Malaysian Tort Law Expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class LegalTortLawOutput(DomainAgentOutputSchema):
    """Structured output for Malaysian Tort Law Expert."""

    domain: str = "legal-tort-law"
