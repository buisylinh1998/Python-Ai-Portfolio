"""Repository tài liệu (nguồn cho RAG)."""
from __future__ import annotations  # annotation lười — tránh trap method `list` che builtin

from sqlalchemy.orm import Session

from ..models import Document


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Document]:
        return self.db.query(Document).order_by(Document.id.desc()).all()

    def get(self, doc_id: int) -> Document | None:
        return self.db.get(Document, doc_id)

    def create(self, title: str, content: str, source: str = "internal") -> Document:
        doc = Document(title=title, content=content, source=source)
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def search_keyword(self, words: list[str], limit: int = 4) -> list[Document]:
        """FALLBACK khi không có API key: quét tài liệu chứa từ khoá (LIKE).
        Đơn giản nhưng đủ dùng để demo luồng RAG không cần tiền."""
        query = self.db.query(Document)
        for word in words:
            query = query.filter(Document.content.ilike(f"%{word}%"))
        return query.limit(limit).all()
