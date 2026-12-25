from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AgentDispatchRequest(BaseModel):
    agent_type: str = Field(min_length=1)
    goal: str = Field(min_length=1)
    matter_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
