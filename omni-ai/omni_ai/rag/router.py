"""Router RAG — upload tài liệu, danh sách, xoá, hỏi đáp có citation."""
from fastapi import APIRouter, Depends, UploadFile

from ..core.database import get_db
from ..core.exceptions import ValidationError
from ..security.deps import get_current_user
from ..auth.models import User
from .schemas import RagAskRequest, RagAskResponse
from .service import RagService

router = APIRouter(prefix="/rag", tags=["rag"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10MB


@router.post("/documents/upload", status_code=201, summary="Upload tài liệu → parse → chunk → index (RAG ingest)")
async def upload_document(
    file: UploadFile,
    title: str = "",
    user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    data = await file.read()
    if len(data) > 10 * 1024 * 1024:
        raise ValidationError("File vượt 10MB")
    if not data:
        raise ValidationError("File rỗng")
    doc_title = (title or file.filename or "tài liệu").strip()
    return await RagService(db, user).ingest(doc_title, file.filename, file.content_type or "", data)


@router.get("/documents", summary="Danh sách tài liệu của tôi")
def my_documents(user: User = Depends(get_current_user), db=Depends(get_db)):
    docs = RagService(db, user).list_documents()
    return [
        {"id": d.id, "title": d.title, "filename": d.filename, "pages": d.pages,
         "chunks": d.chunks, "indexed": d.indexed}
        for d in docs
    ]


@router.delete("/documents/{document_id}", summary="Xoá tài liệu (+ xoá chỉ mục Qdrant)")
def delete_document(document_id: int, user: User = Depends(get_current_user), db=Depends(get_db)):
    return RagService(db, user).delete(document_id)


@router.post("/ask", response_model=RagAskResponse, summary="Hỏi đáp trên tài liệu của tôi (citation trang)")
async def rag_ask(payload: RagAskRequest, user: User = Depends(get_current_user), db=Depends(get_db)):
    return await RagService(db, user).ask(payload.question)
