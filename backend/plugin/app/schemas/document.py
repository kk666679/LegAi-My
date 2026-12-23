from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    id: UUID
    matter_id: UUID
    filename: str
    content_type: str | None = None
    storage_uri: str | None = None
    sha256: str | None = None
    doc_type: str
    jurisdiction: str
    language: str
    privilege: str
    in_force: bool = True
    legal_document_id: int | None = None
    created_at: datetime
    updated_at: datetime | None = None
    status: str | None = None
    progress: int | None = None
    error: str | None = None
    chunk_count: int | None = None
    has_embeddings: bool | None = None
    size_bytes: int | None = None
    meta: dict[str, Any] = Field(default_factory=dict)

    model_config = {"from_attributes": True}


class DocumentStatusOut(BaseModel):
    id: UUID
    matter_id: UUID
    filename: str
    status: str
    progress: int = 0
    error: str | None = None
    chunk_count: int = 0
    has_embeddings: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
