from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianBankingFinanceExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-banking-finance-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianBankingFinanceExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-banking-finance-expert."""

    domain: str = "malaysian-banking-finance-expert"
