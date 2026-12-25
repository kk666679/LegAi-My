from enum import StrEnum

from pydantic import BaseModel


class PrivacyAction(StrEnum):
    DETECT = "detect"
    REDACT = "redact"
    BOTH = "both"


class LegalPrivacyInput(BaseModel):
    text: str
    action: PrivacyAction = PrivacyAction.BOTH


class LegalPrivacyOutput(BaseModel):
    hasPII: bool
    detectedTypes: list[str]
    redactedText: str | None = None