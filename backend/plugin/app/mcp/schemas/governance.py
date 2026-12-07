from __future__ import annotations

from pydantic import BaseModel, Field


class GovernanceDecisionRequest(BaseModel):
    action: str = Field(min_length=1)
    resource: str = Field(min_length=1)
    actor_id: str | None = None
    matter_id: str | None = None
