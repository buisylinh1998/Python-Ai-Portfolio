"""Bảng ngân sách tháng — feature đầu tiên thêm SAU khi có kiến trúc đầy đủ.

Luật nghiệp vụ: mỗi user đặt đúng 1 ngân sách cho 1 tháng.
UniqueConstraint(user_id, month) = DB tự chặn trùng ở tầng cuối cùng —
service đã kiểm tra trước, đây là "lưới bảo vệ kép" chuẩn production.
"""
from sqlalchemy import Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (UniqueConstraint("user_id", "month", name="uq_budget_user_month"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    month: Mapped[str] = mapped_column(String(7))  # dạng "YYYY-MM" — lưu chuỗi đủ dùng,
    # không cần kiểu Date vì luôn là THÁNG (ngày không ý nghĩa)
    amount: Mapped[float] = mapped_column(Float)
