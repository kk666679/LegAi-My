from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

MatterStatus = Literal["open", "active", "on_hold", "closed", "archived", "intake"]
Priority = Literal["low", "medium", "high", "urgent"]


class MatterCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str | None = None
    jurisdiction: str = "MY"
    legal_system: str = "common_law"
    language: str = "en"
    client_id: UUID | None = None
    matter_type: str | None = None
    priority: Priority | None = None
    court: str | None = None
    case_number: str | None = None
    assigned_to: str | None = None
    deadline_at: datetime | None = None


class MatterUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None
    status: str | None = None
    jurisdiction: str | None = None
    legal_system: str | None = None
    language: str | None = None
    client_id: UUID | None = None
    matter_type: str | None = None
    priority: Priority | None = None
    court: str | None = None
    case_number: str | None = None
    assigned_to: str | None = None
    deadline_at: datetime | None = None


class ClientSummary(BaseModel):
    id: UUID
    name: str


class MatterOut(BaseModel):
    id: UUID
    client_id: UUID | None = None
    client: ClientSummary | None = None
    title: str
    description: str | None = None
    jurisdiction: str
    legal_system: str
    language: str
    status: str
    matter_number: str | None = None
    matter_type: str | None = None
    priority: str | None = None
    court: str | None = None
    case_number: str | None = None
    assigned_to: str | None = None
    deadline_at: datetime | None = None
    opened_at: datetime | None = None
    last_activity_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None
    meta: dict[str, Any] = Field(default_factory=dict)

    model_config = {"from_attributes": True, "extra": "allow"}


class MatterListOut(BaseModel):
    matters: list[MatterOut]
    next_cursor: str | None = None
    has_more: bool = False
    total: int | None = None


class MatterStatsOut(BaseModel):
    total: int
    by_status: dict[str, int] = Field(default_factory=dict)
    by_priority: dict[str, int] = Field(default_factory=dict)
    by_type: dict[str, int] = Field(default_factory=dict)


class MatterEventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    event_date: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MatterTimelineEventOut(BaseModel):
    id: str
    matter_id: str
    event_type: str
    title: str
    description: str | None = None
    event_date: datetime | None = None
    actor_id: str | None = None
    source: str = "audit"
    metadata: dict[str, Any] = Field(default_factory=dict)


class RiskScoreOut(BaseModel):
    id: str
    matter_id: str
    category: str
    score: float
    label: str
    reason: str | None = None
    assessed_at: datetime | None = None


class AlertOut(BaseModel):
    id: str
    matter_id: str
    title: str
    description: str | None = None
    severity: str = "medium"
    status: str = "open"
    created_at: datetime | None = None


class AttentionOut(BaseModel):
    overdue: list[dict[str, Any]] = Field(default_factory=list)
    deadline_soon: list[dict[str, Any]] = Field(default_factory=list)
    pending_approvals: list[dict[str, Any]] = Field(default_factory=list)
    high_risk: list[dict[str, Any]] = Field(default_factory=list)
