"""Models RAG — Document (metadata) + DocumentChunk (text + trang, nguồn keyword-fallback).

Qdrant chỉ là CHỈ MỤC semantic; MySQL/PG giữ bản gốc + chunks — khi Qdrant chết
hoặc chưa có key, retrieval keyword vẫn chạy trên bảng chunks.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    filename: Mapped[str] = mapped_column(String(255), default="")
    mime: Mapped[str] = mapped_column(String(100), default="")
    pages: Mapped[int] = mapped_column(Integer, default=0)      # số trang (pdf) — 0 nếu không có khái niệm trang
    chunks: Mapped[int] = mapped_column(Integer, default=0)
    indexed: Mapped[int] = mapped_column(Integer, default=0)    # số chunk lên Qdrant (0 khi mock/no-key)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    chunks_rel: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document_rel", lazy="selectin", order_by="DocumentChunk.chunk_index"
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)  # PDF có trang, DOCX không
    text: Mapped[str] = mapped_column(Text)

    document_rel: Mapped["Document"] = relationship(back_populates="chunks_rel")
