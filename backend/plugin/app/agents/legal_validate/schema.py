from enum import StrEnum

from pydantic import BaseModel


class CitationStatus(StrEnum):
    VALID = "valid"
    OVERRULED = "overruled"
    DISTINGUISHED = "distinguished"
    QUESTIONED = "questioned"
    INVALID = "invalid"
    WARNING = "warning"


class CitationResult(BaseModel):
    citation: str
    status: CitationStatus
    caseName: str | None = None
    year: int | None = None
    message: str | None = None


class Summary(BaseModel):
    total: int
    valid: int
    overruled: int
    warning: int


class LegalValidateInput(BaseModel):
    citations: list[str]


class LegalValidateOutput(BaseModel):
    valid: bool
    hasOverruled: bool
    citations: list[CitationResult]
    summary: Summary