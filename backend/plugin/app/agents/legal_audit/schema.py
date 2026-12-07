from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LegalHoldInput(BaseModel):
    action: Literal["legal_hold"]
    userId: str
    reason: str


class ForgetUserInput(BaseModel):
    action: Literal["forget_user"]
    userId: str


class AuditLogInput(BaseModel):
    action: Literal["audit_log"]
    resourceType: str
    resourceId: str


LegalAuditInput = LegalHoldInput | ForgetUserInput | AuditLogInput


class LegalAuditOutput(BaseModel):
    success: bool
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())