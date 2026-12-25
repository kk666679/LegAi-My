from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RAGQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=8, ge=1, le=30)
    jurisdiction: str | None = None
    language: str | None = None
    verified_only: bool = False
    include_context: bool = False


class RAGSource(BaseModel):
    chunk_id: int | str | None = None
    document_id: int | str | None = None
    source_id: str | None = None
    citation: str | None = None
    title: str | None = None
    paragraph_ref: str | None = None
    page_ref: int | None = None
    score: float | None = None
    excerpt: str | None = None


class RAGQueryResponse(BaseModel):
    answer: str
    sources: list[RAGSource]
    citations: list[dict[str, Any]]
    draft_only: bool = True
    verification_status: str = "draft_unverified"
    retrieval_count: int = 0
    model: str | None = None
    grounded: bool = False
    context: list[dict[str, Any]] | None = None
