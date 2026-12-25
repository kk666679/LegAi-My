from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class JurisdictionEnum(StrEnum):
    MALAYSIA = "Malaysia"
    COMMONWEALTH = "Commonwealth"
    INTERNATIONAL = "International"


class PropertyTypeEnum(StrEnum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    AGRICULTURAL = "agricultural"


class TransactionTypeEnum(StrEnum):
    SUB_SALE = "sub-sale"
    DEVELOPER = "developer"
    AUCTION = "auction"


class CitationContext(BaseModel):
    citation: str | None = None
    content: str
    confidence: float | None = Field(None, ge=0, le=1)


class ConveyancingInputSchema(BaseModel):
    query: str = Field(..., min_length=1, description="Legal question is required")
    context: list[CitationContext] | None = None
    requiresCaseRetrieval: bool = True
    jurisdiction: JurisdictionEnum = JurisdictionEnum.MALAYSIA
    includeEthicsNotice: bool = True
    traceId: str | None = None

    # conveyancing-specific
    propertyValue: float | None = None
    propertyType: PropertyTypeEnum | None = None
    transactionType: TransactionTypeEnum = TransactionTypeEnum.SUB_SALE
    isFirstTimeBuyer: bool = False
    bumiLot: bool = False

    @property
    def is_auction_without_value(self) -> bool:
        return self.transactionType == TransactionTypeEnum.AUCTION and self.propertyValue is None


class CitationOutput(BaseModel):
    citation: str
    holding: str
    confidence: float
    status: Literal["good_law", "applied", "distinguished", "overruled"]


class ConveyancingOutputSchema(BaseModel):
    answer: str
    citations: list[CitationOutput] | None = None
    confidenceScore: float = Field(..., ge=0, le=1)
    requiresLawyerReview: bool
    ethicsNotice: str | None = None
    traceId: str
    processingTimeMs: float