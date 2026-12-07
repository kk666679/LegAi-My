from enum import StrEnum

from pydantic import BaseModel, Field


class JurisdictionEnum(StrEnum):
    FC = "FC"
    CA = "CA"
    HC = "HC"
    SC = "SC"
    MC = "MC"


class AnalysisTypeEnum(StrEnum):
    FULL = "full"
    BRIEF = "brief"
    OPINION = "opinion"


class CitationInput(BaseModel):
    caseName: str
    citation: str
    relevance: str | None = None


class LegalAnalyseInput(BaseModel):
    facts: str = Field(..., min_length=50)
    issues: list[str] | None = None
    citations: list[CitationInput] | None = None
    jurisdiction: JurisdictionEnum = JurisdictionEnum.HC
    analysisType: AnalysisTypeEnum = AnalysisTypeEnum.FULL


class LegalIssue(BaseModel):
    issue: str
    analysis: str
    supportingCases: list[str]
    counterArguments: list[str] | None = None


class ApplicableLaw(BaseModel):
    statute: str
    section: str | None = None
    relevance: str


class StrengthsWeaknesses(BaseModel):
    strengths: list[str]
    weaknesses: list[str]


class LegalAnalyseOutput(BaseModel):
    caseType: str
    jurisdiction: str
    legalIssues: list[LegalIssue]
    applicableLaw: list[ApplicableLaw]
    ratioDecidendi: list[str]
    winProbability: int = Field(..., ge=0, le=100)
    confidenceScore: float = Field(..., ge=0, le=1)
    strengthsWeaknesses: StrengthsWeaknesses
    recommendations: list[str]