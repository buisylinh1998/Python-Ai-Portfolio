"""Endpoints tài liệu — nguồn dữ liệu cho RAG.

POST sẽ chạy trọn pipeline INGEST: lưu MySQL → chunk → embed → Qdrant
(cần LLM_API_KEY để index; không có key vẫn lưu được — chỉ thiếu semantic search).
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..repositories import DocumentRepository
from ..services import DocumentService
from .deps import get_current_admin, get_current_user

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    source: str = Field(default="internal", max_length=200)


@router.get("", summary="Danh sách tài liệu")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return DocumentRepository(db).list()


@router.post("", status_code=201, summary="Thêm tài liệu + INDEX vào Qdrant (chỉ ADMIN)")
async def create_document(
    payload: DocumentCreate,
    user: User = Depends(get_current_admin),   # PHÂN QUYỀN: tài liệu ảnh hưởng câu trả lời RAG
    db: Session = Depends(get_db),
):
    # async def vì pipeline gọi LLM API (embeddings) — bài Async/Await tuần 2
    return await DocumentService(db).add(payload.title, payload.content, payload.source)
