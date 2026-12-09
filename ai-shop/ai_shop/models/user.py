"""Bảng người dùng — giống expense-tracker (JWT + bcrypt)."""
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    # PHÂN QUYỀN (tuần 4/7): "admin" = sửa sản phẩm/tài liệu, duyệt tool ghi dữ liệu
    # "customer" = chỉ đặt hàng + xem dữ liệu của mình. User ĐẦU TIÊN đăng ký
    # tự động thành admin (bootstrap — xem auth_service.register).
    role: Mapped[str] = mapped_column(String(20), default="customer")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
