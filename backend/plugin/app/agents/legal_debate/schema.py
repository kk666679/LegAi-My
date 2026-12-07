from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class PerspectiveEnum(StrEnum):
    BOTH = "both"
    PLAINTIFF = "plaintiff"
    DEFENDANT = "defendant"


class ArgumentStrength(StrEnum):
    STRONG = "strong"
    MODERATE = "moderate"
    WEAK = "weak"


class Argument(BaseModel):
    point: str
    supportingAuthorities: list[str]
    strength: ArgumentStrength


class LegalDebateInput(BaseModel):
    analysis: Any
    perspective: PerspectiveEnum = PerspectiveEnum.BOTH


class LegalDebateOutput(BaseModel):
    plaintiffArguments: list[Argument]
    defendantArguments: list[Argument]
    likelyOutcome: str
    keyCases: list[str]