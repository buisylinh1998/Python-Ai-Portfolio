"""Bảng sản phẩm — trung tâm của cửa hàng.

Điểm học được so với Expense:
    stock: Int — số lượng tồn kho. Order tạo mới sẽ TRỪ cột này trong cùng
    1 transaction (xem repositories/order.py) — bài Transaction tuần 3.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[float] = mapped_column(Float)
    stock: Mapped[int] = mapped_column(Integer, default=0, index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    category_rel: Mapped["Category"] = relationship(back_populates="products", lazy="selectin")

    @property
    def category(self) -> str:
        """Tên danh mục dạng chuỗi cho JSON (client không cần biết category_id)."""
        return self.category_rel.name
