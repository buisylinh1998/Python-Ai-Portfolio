"""Bảng danh mục (Level 4, bài 32 — Relationship Expense–Category).

Category là bảng riêng (không còn tuple cứng như bản JSON) nhờ vậy người
dùng thêm danh mục mới được qua POST /categories.
"""
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base

if TYPE_CHECKING:
    from .expense import Expense

# Danh mục mặc định — nạp 1 lần lúc khởi động app (xem lifespan trong main.py)
DEFAULT_CATEGORIES = ("food", "transport", "shopping", "other")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)

    # 1 category — nhiều expense (chiều ngược của FK ở bảng expenses)
    expenses: Mapped[list["Expense"]] = relationship(back_populates="category_rel")
