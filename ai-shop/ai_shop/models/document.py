"""Bảng tài liệu nội bộ — NGUỒN cho RAG (tuần 6).

VD: chính sách hoàn tiền, hướng dẫn vận chuyển, quy trình đổi trả...
AI trả lời câu hỏi kiểu "tìm tài liệu hướng dẫn hoàn tiền" sẽ检索 từ đây.
Nội dung gốc lưu MySQL (nguồn sự thật); bản CHUNK + VECTOR lưu Qdrant
(xem rag_service.ingest) — MySQL = tài liệu gốc, Qdrant = chỉ mục tìm kiếm.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(200), default="internal")  # tên file/URL gốc
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
