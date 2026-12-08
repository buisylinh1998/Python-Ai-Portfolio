"""Đơn hàng — mô hình 2 bảng kinh điển của e-commerce (giống mọi shop thật):

    orders       = "hóa đơn"      (user nào, tổng bao nhiêu, lúc nào)
    order_items  = "dòng hóa đơn" (mỗi dòng = 1 sản phẩm + số lượng + GIÁ THỜI ĐIỂM MUA)

Vì sao order_items lưu thêm unit_price dù products đã có price?
Vì giá sản phẩm ĐỔI theo thời gian, mà đơn hàng cũ phải giữ nguyên giá lúc mua
— quy tắc bất biến của dữ liệu hóa đơn (học từ mọi hệ shop thật).
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    total: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(20), default="completed")  # completed/cancelled
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order_rel", lazy="selectin")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Float)  # GIÁ LÚC MUA (không đổi theo products)

    order_rel: Mapped["Order"] = relationship(back_populates="items")
