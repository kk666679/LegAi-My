from __future__ import annotations

from pydantic import BaseModel, Field


class ComplianceCheckRequest(BaseModel):
    domain: str = Field(min_length=1)
    action: str = Field(min_length=1)
    matter_id: str | None = None
