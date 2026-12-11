"""Models security — AUDIT LOG (G9): nhật ký hoạt động vào PostgreSQL.

Production yêu cầu mục 14 của prompt: "Ghi log các bước hoạt động của Agent,
Tool Calling, lỗi và kết quả thực thi" — bảng này là nơi tập trung đó.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(50), index=True)   # tool_execute · approval_approved · admin_delete_user…
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )