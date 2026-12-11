"""Router web research."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..security.deps import get_current_user
from .service import research

router = APIRouter(prefix="/research", tags=["web research"])


class ResearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    max_results: int = Field(default=5, ge=1, le=10)


@router.post("/search", summary="Tìm Internet + crawl (cần TAVILY_API_KEY; không có → mode unavailable)")
async def search_web(payload: ResearchRequest, user=Depends(get_current_user)):
    return await research(payload.query, payload.max_results)
