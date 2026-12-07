from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AgentRunRequest(BaseModel):
    goal: str = Field(min_length=3, max_length=4000)


class AgentRunOut(BaseModel):
    id: UUID
    matter_id: UUID
    agent_type: str
    goal: str
    status: str
    severity: str
    needs_human_review: bool
    draft_only: bool
    tokens_used: int
    steps_count: int
    result: dict[str, Any]
    error: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class AgentRunAccepted(BaseModel):
    task_id: str
    run_id: UUID
    status: str
