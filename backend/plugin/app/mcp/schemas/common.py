from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class MCPEnvelope(BaseModel):
    tool: str
    ok: bool = True
    draft_only: bool = True
    verification_status: str = "draft_unverified"
    citations: list[dict[str, Any]] = Field(default_factory=list)
    audit_ref: str | None = None
    data: Any = None
    error: dict[str, Any] | None = None


class MCPToolCall(BaseModel):
    name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)
    request_id: str | None = None
    actor_id: str | None = None
    matter_id: str | None = None


class MCPToolDescriptor(BaseModel):
    name: str
    description: str
    category: str = "general"
    write: bool = False
    executable: bool = True
    input_schema: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
