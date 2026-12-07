from typing import Any, Literal

from pydantic import BaseModel, Field


class PreviousMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Context(BaseModel):
    userId: str | None = None
    caseId: str | None = None
    previousMessages: list[PreviousMessage] | None = None


class MasterInput(BaseModel):
    message: str = Field(..., min_length=1, description="Message is required")
    context: Context | None = None


class MasterOutput(BaseModel):
    agentRouted: str
    response: Any
    reasoningChain: list[str] | None = None