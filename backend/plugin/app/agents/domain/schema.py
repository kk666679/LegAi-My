from enum import StrEnum

from pydantic import BaseModel, Field


class JurisdictionEnum(StrEnum):
    MALAYSIA = "Malaysia"
    COMMONWEALTH = "Commonwealth"
    INTERNATIONAL = "International"


class CitationStatusEnum(StrEnum):
    GOOD_LAW = "good_law"
    APPLIED = "applied"
    DISTINGUISHED = "distinguished"
    OVERRULED = "overruled"


class CitationContext(BaseModel):
    citation: str | None = None
    content: str
    confidence: float | None = Field(None, ge=0, le=1)


class BaseDomainInputSchema(BaseModel):
    query: str = Field(..., min_length=1, description="Legal question is required")
    context: list[CitationContext] | None = None
    requiresCaseRetrieval: bool = True
    jurisdiction: JurisdictionEnum = JurisdictionEnum.MALAYSIA
    includeEthicsNotice: bool = True
    traceId: str | None = None


class CitationOutput(BaseModel):
    citation: str
    holding: str
    confidence: float
    status: CitationStatusEnum


class BaseDomainOutputSchema(BaseModel):
    answer: str
    citations: list[CitationOutput] | None = None
    confidenceScore: float = Field(..., ge=0, le=1)
    requiresLawyerReview: bool
    ethicsNotice: str | None = None
    traceId: str
    processingTimeMs: float


class DomainAgentOutputSchema(BaseDomainOutputSchema):
    """Generic structured output for domain-skill agents."""

    domain: str | None = None
    authorities: list[dict[str, str | int | float | bool | None]] | None = None
    issues: list[str] | None = None
    risks: list[str] | None = None
    recommendations: list[str] | None = None
    draft_only: bool = True


# Example: Conveyancing-specific schema
class PropertyTypeEnum(StrEnum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    AGRICULTURAL = "agricultural"


class TransactionTypeEnum(StrEnum):
    SUB_SALE = "sub-sale"
    DEVELOPER = "developer"
    AUCTION = "auction"


class ConveyancingInputSchema(BaseDomainInputSchema):
    propertyValue: float | None = None
    propertyType: PropertyTypeEnum | None = None
    transactionType: TransactionTypeEnum = TransactionTypeEnum.SUB_SALE
    isFirstTimeBuyer: bool = False
    bumiLot: bool = False

    @property
    def is_auction_without_value(self) -> bool:
        return self.transactionType == TransactionTypeEnum.AUCTION and self.propertyValue is None