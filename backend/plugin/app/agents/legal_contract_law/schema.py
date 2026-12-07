from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianContractLawExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-contract-law-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianContractLawExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-contract-law-expert."""

    domain: str = "malaysian-contract-law-expert"
