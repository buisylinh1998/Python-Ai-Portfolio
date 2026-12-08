"""Bảng khoản chi (Level 4, bài 29) — mỗi dòng = 1 khoản chi của 1 user.

Từ khóa FK/relationship:
    ForeignKey("users.id")      → cột trỏ sang bảng users (lesson 32)
    relationship(...)           → object lân cận load tự động, không viết JOIN tay
    lazy="selectin"             → load TRƯỚC bằng truy vấn phụ — tránh lỗi
                                  "detached" khi session đã đóng (FastAPI serialize
                                  response sau khi endpoint trả về)
"""
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base

if TYPE_CHECKING:
    from .category import Category
    from .user import User


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    amount: Mapped[float] = mapped_column(Float)
    note: Mapped[str] = mapped_column(String(255), default="")
    payment_method: Mapped[str] = mapped_column(String(50), default="")  # tiền mặt/chuyển khoản/thẻ...
    date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    # Quan hệ: 1 expense thuộc 1 user + 1 category
    user_rel: Mapped["User"] = relationship(back_populates="expenses")
    category_rel: Mapped["Category"] = relationship(back_populates="expenses", lazy="selectin")

    @property
    def category(self) -> str:
        """Tên danh mục dạng chuỗi — schema ExpenseOut đọc thuộc tính này
        (vì JSON client muốn "category": "food", không phải id 1)."""
        return self.category_rel.name
