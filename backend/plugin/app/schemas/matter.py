from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MatterCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str | None = None
    jurisdiction: str = "MY"
    legal_system: str = "common_law"
    language: str = "en"
    client_id: UUID | None = None


class MatterOut(BaseModel):
    id: UUID
    client_id: UUID | None = None
    title: str
    description: str | None = None
    jurisdiction: str
    legal_system: str
    language: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
