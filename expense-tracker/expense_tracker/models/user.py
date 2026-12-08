"""Bảng người dùng (Level 5, bài 37).

Lưu password_hash (bcrypt) — KHÔNG BAO GIỜ lưu mật khẩu thô.
Mỗi user sở hữu expense của riêng mình → Authorization (bài 41) là
mọi truy vấn đều lọc thêm user_id (xem expense_repository).
"""
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base

if TYPE_CHECKING:
    from .expense import Expense


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    expenses: Mapped[list["Expense"]] = relationship(back_populates="user_rel")
