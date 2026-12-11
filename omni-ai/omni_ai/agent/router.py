"""Router agent — /agent/run (đầy đủ) + /agent/run/stream (SSE events)."""
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from ..core.database import get_db
from ..core.exceptions import LLMError
from ..security.deps import get_current_user
from .service import run_agent, stream_agent_events

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=2000, description="Mục tiêu — agent tự lập kế hoạch")


@router.post("/run", summary="AI Agent: tự lập kế hoạch → chọn tool → trả lời")
async def run(payload: AgentRequest, user=Depends(get_current_user), db=Depends(get_db)):
    try:
        return await run_agent(db, user, payload.goal)
    except LLMError as e:
        raise e


@router.post("/run/stream", summary="Agent STREAMING — events theo từng node (plan/execute/reflect)")
async def run_stream(payload: AgentRequest, user=Depends(get_current_user), db=Depends(get_db)):
    async def sse():
        try:
            async for event in stream_agent_events(db, user, payload.goal):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            yield 'data: [DONE]\n\n'
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)}, ensure_ascii=False)}\n\n"
            yield 'data: [DONE]\n\n'

    return StreamingResponse(sse(), media_type="text/event-stream")
