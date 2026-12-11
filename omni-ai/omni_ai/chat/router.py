"""Router chat — POST /chat, /chat/stream, GET conversations."""
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from ..core.database import get_db
from ..security.deps import get_current_user
from .schemas import ChatRequest, ChatResponse, ConversationDetailOut, ConversationOut
from .service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse, summary="Chat với AI (lưu lịch sử PostgreSQL)")
async def chat(payload: ChatRequest, user=Depends(get_current_user), db=Depends(get_db)):
    return await ChatService(db, user).ask(payload.message, payload.conversation_id)


@router.post("/stream", summary="Chat STREAMING (SSE — chữ chạy dần)")
async def chat_stream(payload: ChatRequest, user=Depends(get_current_user), db=Depends(get_db)):
    async def sse():
        async for event in ChatService(db, user).ask_stream(payload.message, payload.conversation_id):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        yield 'data: [DONE]\n\n'

    return StreamingResponse(sse(), media_type="text/event-stream")


@router.get("/conversations", response_model=list[ConversationOut], summary="Danh sách phiên của tôi")
def my_conversations(user=Depends(get_current_user), db=Depends(get_db)):
    return ChatService(db, user).list_conversations()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut,
            summary="Chi tiết phiên + toàn bộ message")
def conversation_detail(conversation_id: int, user=Depends(get_current_user), db=Depends(get_db)):
    return ChatService(db, user).messages_of(conversation_id)
