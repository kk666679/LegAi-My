from enum import StrEnum

from pydantic import BaseModel, Field


class CourtEnum(StrEnum):
    FC = "FC"
    CA = "CA"
    HC = "HC"
    SC = "SC"
    MC = "MC"


class StatusEnum(StrEnum):
    GOOD_LAW = "good_law"
    OVERRULED = "overruled"
    DISTINGUISHED = "distinguished"
    QUESTIONED = "questioned"


class Filters(BaseModel):
    court: CourtEnum | None = None
    yearFrom: int | None = Field(None, ge=1900, le=2026)
    yearTo: int | None = Field(None, ge=1900, le=2026)
    practiceArea: str | None = None


class LegalRetrieveInput(BaseModel):
    query: str = Field(..., min_length=1, description="Search query")
    filters: Filters | None = None
    limit: int = Field(default=10, ge=1, le=50)
    includeSummary: bool = True


class CaseResult(BaseModel):
    id: str
    caseName: str
    citation: str
    court: str
    date: str
    summary: str | None = None
    relevanceScore: float = Field(..., ge=0, le=1)
    status: StatusEnum
    headnotes: list[str] | None = None


class LegalRetrieveOutput(BaseModel):
    cases: list[CaseResult]
    totalResults: int
    queryTime: float
    suggestions: list[str] | None = None