
from pydantic import BaseModel


class DocumentInput(BaseModel):
    content: str
    metadata: dict[str, str]


class LegalIndexInput(BaseModel):
    documents: list[DocumentInput]
    collection: str


class LegalIndexOutput(BaseModel):
    indexed: int
    ids: list[str]