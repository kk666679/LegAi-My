from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.mcp.schemas.research import CitationVerdict


class DraftRequest(BaseModel):
    instruction: str = Field(min_length=1)
    document_type: str = "memo"
    matter_id: str | None = None
    jurisdiction: str = "MY"
    citations: list[dict[str, Any]] = Field(default_factory=list)


class DraftResponse(BaseModel):
    draft_id: str | None = None
    draft_only: bool = True
    verification_status: Literal["verified", "draft_unverified", "refused_unverified"] = "draft_unverified"
    document_type: str
    jurisdiction: str
    matter_id: str | None = None
    instruction_received: str
    outline: list[str] = Field(default_factory=list)
    citations: list[CitationVerdict] = Field(default_factory=list)
    citation_verdicts: list[CitationVerdict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requires_human_approval: bool = False
