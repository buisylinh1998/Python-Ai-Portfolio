"""Endpoints AI CÔNG KHAI — không cần JWT, ai có link cũng chat được.

THIẾT KẾ + ĐÁNH ĐỔI an toàn (đọc kỹ trước khi chia sẻ link):
  - Vì sao tách router public? Vì /ai/ask yêu cầu JWT (mỗi người dùng dữ liệu riêng);
    bot cho khách vãng lai thì KHÔNG có tài khoản → cần đường không auth.
  - ⚠️ Không có auth = KHÔNG biết ai là ai → lộ 2 rủi ro:
      1. Quota LLM bị người lạ xài → phòng bằng RATE LIMIT theo IP (bên dưới)
      2. Dữ liệu kinh doanh nhạy cảm? → các tool trả số liệu TỔNG HỢP (doanh thu,
         top bán, tồn kho) không có dữ liệu cá nhân khách — chấp nhận được cho demo.
         Nếu shop thật có số liệu nhạy cảm → endpoint public phải bị vô hiệu hoá
         hoặc chỉ mở cho tool trắng (whitelist).
  - Rate limit này là BẢN IN-MEMORY (mỗi container có bộ nhớ riêng, restart là mất)
    — mức học/demo. Production: giới hạn bằng Redis hoặc nginx/API gateway (đếm
    tập trung, sống sót qua restart, chia sẻ giữa nhiều instance).
"""
import json
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from ..core import guardrails, llm
from ..core.config import settings
from ..core.database import get_db
from ..schemas import AgentAnswer, AskRequest, ChatRequest
from ..services import AgentService
from ..services.agent_service import CHAT_SYSTEM_PROMPT

router = APIRouter(prefix="/ai/public", tags=["ai public"])

# ---- Rate limit đơn giản: mỗi IP tối đa MAX_REQUESTS request trong WINDOW giây ----
WINDOW_SECONDS = 60
MAX_REQUESTS = 15  # đủ chat vui vẻ, chặn bot quét
_request_log: dict[str, deque] = defaultdict(deque)

# ---- State Management đa lượt (tuần 7): nhớ hội thoại theo session_id ----
# In-memory demo (restart = mất, nhiều instance không chia sẻ) — production:
# lưu Redis/DB. Mỗi session giữ tối đa 8 message (4 lượt) để context không phình.
MAX_HISTORY = 8
_sessions: dict[str, list[dict]] = defaultdict(list)


def _rate_limited(ip: str) -> bool:
    """Trả True nếu IP này đã vượt hạn mức trong cửa sổ thời gian."""
    now = time.time()
    log = _request_log[ip]
    while log and now - log[0] > WINDOW_SECONDS:
        log.popleft()                       # bỏ các request đã quá 60s
    log.append(now)
    return len(log) > MAX_REQUESTS


@router.post("/ask", response_model=AgentAnswer, summary="Agent — không cần đăng nhập (giới hạn 15 req/phút/IP)")
async def public_ask(payload: AskRequest, request: Request, db: Session = Depends(get_db)):
    if _rate_limited(request.client.host):
        return JSONResponse(
            status_code=429,
            content={"detail": "Bạn gửi hơi nhanh — chờ 1 phút rồi thử lại nhé."},
        )

    # STATE ĐA LƯỢT: gửi kèm ngữ cảnh các lượt trước nếu client có session_id
    history = _sessions[payload.session_id][-MAX_HISTORY:] if payload.session_id else None
    result = await AgentService(db).ask(payload.question, history=history)

    if payload.session_id:
        history_log = _sessions[payload.session_id]
        history_log.append({"role": "user", "content": payload.question})
        history_log.append({"role": "assistant", "content": result["answer"]})
        del history_log[:-MAX_HISTORY]
    return result


@router.post("/chat/stream", summary="Streaming chat — không cần đăng nhập (SSE)")
async def public_stream(payload: ChatRequest, request: Request):
    if _rate_limited(request.client.host):
        return JSONResponse(
            status_code=429,
            content={"detail": "Bạn gửi hơi nhanh — chờ 1 phút rồi thử lại nhé."},
        )

    async def event_generator():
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
                "(fallback) Xin chào! Tôi có thể trả lời về sản phẩm, giá, tồn kho, "
                "doanh thu và chính sách của cửa hàng."
            )
            for word in fallback.split(" "):
                yield f"data: {json.dumps({'delta': word + ' '}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
