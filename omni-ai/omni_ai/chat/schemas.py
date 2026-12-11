"""Schemas chat."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = Field(default=None, description="bỏ trống = phiên mới")


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    tokens: int
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    provider: str
    created_at: datetime


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut]


class ChatResponse(BaseModel):
    conversation_id: int
    answer: str
    model: str
    mock: bool = False
    tokens: dict = {}
