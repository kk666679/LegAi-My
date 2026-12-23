from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ResearchQuery(BaseModel):
    query: str = Field(min_length=1)
    matter_id: str | None = None
    jurisdiction: str = "MY"
    limit: int = Field(default=10, ge=1, le=50)


class Provenance(BaseModel):
    source_id: str
    snapshot_hash: str
    snapshot_id: str | None = None
    domain: str | None = None
    verified_at: str | None = None
    source_url: str | None = None
    effective_status: str | None = None


class CitationVerdict(BaseModel):
    citation: str
    status: Literal["verified", "unverified", "unknown"]
    source_id: str | None = None
    note: str | None = None
    provenance: Provenance | None = None
    reasons: list[str] = Field(default_factory=list)


class ResearchResult(BaseModel):
    id: str | None = None
    document_id: str | None = None
    content: str | None = None
    source_id: str | None = None
    citation: str | None = None
    title: str | None = None
    score: float | None = None


class ResearchResponse(BaseModel):
    query_id: str | None = None
    query: str
    results: list[ResearchResult] = Field(default_factory=list)
    count: int = 0
    draft_only: bool = True
    citations: list[CitationVerdict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    verification_status: Literal["verified", "draft_unverified", "refused_unverified"] = "draft_unverified"
    requires_human_approval: bool = False
