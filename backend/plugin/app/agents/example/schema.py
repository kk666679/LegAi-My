from pydantic import BaseModel, Field


class ExampleInput(BaseModel):
    query: str = Field(..., min_length=1, description="User request / question")
    # TODO: add typed fields; keep strict validation.


class ExampleOutput(BaseModel):
    result: dict | list | str | None = None
    citations: list[dict] = []
    gaps: list[str] = []
    draft_only: bool = True
