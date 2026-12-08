"""Endpoints AI (Level 6, bài 49-55).

Cùng một khuôn "Lai rai": 3 tính năng, 3 phong cách dùng LLM:
    POST /ai/ask      → LLM DIỄN GIẢI số liệu DB (có fallback khuôn mẫu)
    POST /ai/search   → embeddings tìm theo Ý (có fallback từ khoá)
    GET  /ai/forecast → không cần LLM — thuần toán (trung bình động)
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import AskRequest, AskResponse, ForecastResponse, SearchRequest, SearchResponse
from ..services import AiService, ExpenseService
from .deps import get_current_user

router = APIRouter(prefix="/ai", tags=["ai"])


def _ai_service(db: Session) -> AiService:
    return AiService(ExpenseService(db))


@router.post("/ask", response_model=AskResponse, summary='Hỏi đáp: "Tháng này tôi tiêu nhiều nhất vào đâu?"')
def ask(
    payload: AskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Lưu ý kiến trúc: số liệu lấy từ MySQL TRƯỚC, LLM chỉ được nhìn thấy
    # số liệu đó — không bao giờ để LLM "nhớ" hay bịa số.
    return _ai_service(db).ask(user.id, payload.question, payload.month)


@router.post("/search", response_model=SearchResponse, summary="Tìm khoản chi theo ý nghĩa (embeddings)")
def search(
    payload: SearchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _ai_service(db).search_notes(user.id, payload.query, payload.limit)


@router.get("/forecast", response_model=ForecastResponse, summary="Dự đoán chi tiêu tháng tới")
def forecast(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _ai_service(db).forecast(user.id)
