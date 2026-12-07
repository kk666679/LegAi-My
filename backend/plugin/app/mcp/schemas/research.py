from __future__ import annotations

from pydantic import BaseModel, Field


class ResearchQuery(BaseModel):
    query: str = Field(min_length=1)
    matter_id: str | None = None
    jurisdiction: str = "MY"
    limit: int = Field(default=10, ge=1, le=50)
