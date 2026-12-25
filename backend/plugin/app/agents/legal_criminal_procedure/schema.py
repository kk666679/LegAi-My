from __future__ import annotations

from pydantic import Field

from app.agents.domain.schema import BaseDomainInputSchema, DomainAgentOutputSchema


class MalaysianCriminalProcedureExpertInput(BaseDomainInputSchema):
    """Input schema for malaysian-criminal-procedure-expert."""

    matter_context: str | None = Field(default=None, description="Optional matter-specific context")


class MalaysianCriminalProcedureExpertOutput(DomainAgentOutputSchema):
    """Structured output for malaysian-criminal-procedure-expert."""

    domain: str = "malaysian-criminal-procedure-expert"
