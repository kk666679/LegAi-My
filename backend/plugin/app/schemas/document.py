from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: UUID
    matter_id: UUID
    filename: str
    content_type: str | None
    storage_uri: str
    sha256: str
    doc_type: str
    jurisdiction: str
    language: str
    privilege: str
    in_force: bool
    legal_document_id: int | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
