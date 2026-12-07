from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class TestType(StrEnum):
    GOLD_EVAL = "gold_eval"
    BENCHMARK = "benchmark"
    CREDIBILITY = "credibility"


class LegalTestInput(BaseModel):
    testType: TestType
    dataset: str | None = None


class LegalTestOutput(BaseModel):
    passed: bool
    score: float
    details: dict[str, Any]