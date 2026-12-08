"""Schemas người dùng (Level 5)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr                       # sai định dạng email → 422 tự động
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    """Chú ý: KHÔNG có password_hash ở đây — không bao giờ trả mật khẩu ra ngoài."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
