"""Schemas người dùng — giống expense-tracker."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    """KHÔNG có password_hash — không bao giờ trả mật khẩu ra ngoài.
    role = phân quyền ("admin"/"customer") — UI hiển thị theo vai."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
