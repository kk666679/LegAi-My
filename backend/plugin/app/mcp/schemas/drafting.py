from __future__ import annotations

from pydantic import BaseModel, Field


class DraftRequest(BaseModel):
    instruction: str = Field(min_length=1)
    document_type: str = "memo"
    matter_id: str | None = None
    jurisdiction: str = "MY"
