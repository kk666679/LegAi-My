from __future__ import annotations

from pydantic import BaseModel, Field


class RegulatoryQuery(BaseModel):
    query: str = Field(min_length=1)
    jurisdiction: str = "MY"
    in_force_only: bool = True
