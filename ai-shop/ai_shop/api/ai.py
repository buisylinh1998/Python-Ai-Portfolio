"""Endpoints AI — Agent (tuần 7), Streaming SSE (tuần 5), RAG docs (tuần 6).

Đặc điểm chung: các hàm là ASYNC (async def) vì gọi LLM API mất vài chục giây
— async nhả worker đi phục vụ request khác trong lúc chờ (bài Async/Await).

FALLBACK TOÀN CỤ: chưa cấu hình LLM_API_KEY → mọi endpoint vẫn trả kết quả
hữu ích (fallback cục bộ) — project demo được đầy đủ không cần tiền.
"""
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..core import guardrails, llm
from ..core.config import settings
from ..core.database import get_db
from ..models import User
from ..schemas import AgentAnswer, AskRequest, ChatRequest, DocSearchResponse
from ..services import AgentService, DocumentService
from ..services.agent_service import CHAT_SYSTEM_PROMPT
from .deps import get_current_admin, get_current_user

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/ask", response_model=AgentAnswer, summary="AGENT: hỏi đáp kinh doanh (tự chọn tool)")
async def ask(
    payload: AskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # VD câu hỏi: "Sản phẩm nào bán chạy nhất?"
    # → agent chọn tool get_sales_stats → lấy MySQL → LLM diễn giải → answer + tool_trace
    return await AgentService(db).ask(payload.question)


# ---- HUMAN APPROVAL (tuần 7) — duyệt/từ chối tool GHI ĐỔI dữ liệu ----

@router.post("/approvals/{approval_id}/approve", summary="✅ Duyệt phiếu (chỉ ADMIN) → thực thi tool ghi dữ liệu")
async def approve(
    approval_id: str,
    user: User = Depends(get_current_admin),   # HUMAN APPROVAL = "người có quyền" duyệt
    db: Session = Depends(get_db),
):
    from ..services.agent_service import execute_approved
    return execute_approved(approval_id, db)


@router.post("/approvals/{approval_id}/reject", summary="🚫 Từ chối phiếu (chỉ ADMIN)")
async def reject(
    approval_id: str,
    user: User = Depends(get_current_admin),
):
    from ..services.agent_service import reject_pending
    return reject_pending(approval_id)


@router.post("/chat/stream", summary="STREAMING: trả lời chạy ra từng miếng (SSE)")
async def chat_stream(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
):
    """Server-Sent Events: response là chuỗi các dòng 'data: {...}' — browser JS
    dùng EventSource/fetch-stream đọc dần, chữ hiện ra như ChatGPT.

   Có key  → passthrough từng delta từ provider (llm.chat_stream)
    Không key → tự bẻ câu trả lời fallback thành từng từ yield ra (cùng format!)"""
    async def event_generator():
        # INPUT GUARDRAIL (checklist 7): chặn injection cả trên đường streaming
        try:
            message = guardrails.guard_user_question(payload.message)
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
            return

        if settings.llm_api_key:
            try:
                async for delta in llm.chat_stream([
                    {"role": "system", "content": CHAT_SYSTEM_PROMPT},
                    {"role": "user", "content": guardrails.wrap_user_content(message)},
                ]):
                    yield f"data: {json.dumps({'delta': delta}, ensure_ascii=False)}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
        else:
            fallback = (
                f"(fallback) Bạn hỏi: '{payload.message}'. "
                "Tôi là trợ lý bán hàng — hãy hỏi về sản phẩm, giá, tồn kho hoặc chính sách. "
                "Cấu hình LLM_API_KEY trong .env để có câu trả lời AI thật."
            )
            for word in fallback.split(" "):
                yield f"data: {json.dumps({'delta': word + ' '}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/search-docs", response_model=DocSearchResponse, summary="RAG: tìm tài liệu nội bộ (semantic)")
async def search_docs(
    payload: AskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # VD: "Tìm tài liệu hướng dẫn hoàn tiền" → chunks khớp nghĩa nhất + citation title
    return await DocumentService(db).search(payload.question)
