from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class WorkflowType(StrEnum):
    FULL_CASE = "full-case"
    DOCUMENT_ONLY = "document-only"
    QUICK_ANSWER = "quick-answer"


class LegalOrchestrateInput(BaseModel):
    workflow: WorkflowType
    input: dict[str, Any]


class LegalOrchestrateOutput(BaseModel):
    results: dict[str, Any]
    duration: float
    steps: list[str]