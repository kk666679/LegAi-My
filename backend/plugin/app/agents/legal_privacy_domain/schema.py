from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class LegalPrivacyDomainInput(BaseDomainInputSchema):
    """Input schema for legal-privacy-domain."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class LegalPrivacyDomainOutput(DomainAgentOutputSchema):
    """Structured output for legal-privacy-domain."""

    domain: str = "legal-privacy-domain"
