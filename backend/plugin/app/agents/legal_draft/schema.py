from enum import StrEnum
from typing import Literal

from pydantic import BaseModel


class DocType(StrEnum):
    WRIT = "WRIT"
    AFFIDAVIT = "AFFIDAVIT"
    SUBMISSION = "SUBMISSION"
    COMPLAINT = "COMPLAINT"
    LETTER_OF_DEMAND = "LETTER_OF_DEMAND"


class FormatType(StrEnum):
    MARKDOWN = "markdown"
    DOCX = "docx"
    PDF = "pdf"


class ToneType(StrEnum):
    NEUTRAL = "neutral"
    ADVERSARIAL = "adversarial"
    PERSUASIVE = "persuasive"


class Parties(BaseModel):
    plaintiff: str
    defendant: str
    court: str
    caseNumber: str | None = None


class LegalDraftInput(BaseModel):
    docType: DocType
    parties: Parties
    facts: str
    reliefSought: str | None = None
    citations: list[str] | None = None
    format: FormatType = FormatType.MARKDOWN
    tone: ToneType = ToneType.NEUTRAL


class LegalDraftOutput(BaseModel):
    jobId: str
    document: str
    status: Literal["queued", "completed"]
    citationsValidated: bool
    format: str