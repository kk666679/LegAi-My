from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class EffectiveStatus(str, Enum):
    in_force = "in_force"
    not_yet = "not_yet"
    partially_in_force = "partially_in_force"
    repealed = "repealed"
    status_unverified = "status_unverified"


class VerificationState(str, Enum):
    verified = "verified"
    metadata_only = "metadata_only"
    unverified = "unverified"


class SourceTimeline(BaseModel):
    model_config = ConfigDict(extra="forbid")

    royalAssentAt: str | None = None
    publishedAt: str | None = None
    commencedAt: str | None = None
    effectiveStatus: EffectiveStatus = EffectiveStatus.status_unverified
    amendmentHistory: list[dict[str, Any]] = Field(default_factory=list)
    revisionVersion: str | None = None
    commencementRemark: str | None = None
    territorialScope: str | None = None


class SystemTimeline(BaseModel):
    model_config = ConfigDict(extra="forbid")

    retrievedAt: datetime | str | None = None
    sourceSnapshotId: str | None = None
    verifiedAt: datetime | str | None = None
    verifiedBy: str | None = None
    indexedAt: datetime | str | None = None
    embeddingModel: str | None = None
    contentHash: str | None = None


class Verification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sourceVerification: VerificationState = VerificationState.unverified
    contentVerification: VerificationState = VerificationState.unverified
    statusVerification: VerificationState = VerificationState.unverified
    verificationRequired: bool = True


class VerificationEvidence(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: str
    url: str | None = None
    note: str | None = None


class LegalReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actNo: int | None = None
    section: str | None = None
    subsection: str | None = None
    revisionVersion: str | None = None


class LegalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    actNo: int | None = None
    titleEn: str | None = None
    titleMs: str | None = None
    jurisdiction: str = "Malaysia"
    source: str = "LOM_AGC"
    sourceUrl: str | None = None
    sourceTimeline: SourceTimeline = Field(default_factory=SourceTimeline)
    systemTimeline: SystemTimeline = Field(default_factory=SystemTimeline)
    verification: Verification = Field(default_factory=Verification)
    verificationEvidence: list[VerificationEvidence] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)


class LegalChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunkId: str
    parentRecordId: str
    legalReference: LegalReference
    sourceTimeline: SourceTimeline
    systemTimeline: SystemTimeline
    contentVerification: VerificationState = VerificationState.unverified
    text: str
    language: Literal["en", "ms", "mixed", "unknown"] = "unknown"


class CitationCheckResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    citationAllowed: bool
    reasons: list[str]
    effectiveStatus: str | None
    sourceTimeline: SourceTimeline
    systemTimeline: SystemTimeline
