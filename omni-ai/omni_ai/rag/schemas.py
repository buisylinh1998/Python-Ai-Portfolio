"""Schemas RAG."""
from pydantic import BaseModel, Field


class RagAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class RagAskResponse(BaseModel):
    answer: str
    sources: list[dict]
    mode: str
