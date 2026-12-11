"""TAVILY SEARCH (G4) — API tìm kiếm web dành cho LLM.

Không có TAVILY_API_KEY → raise WebSearchUnavailable — service trả kết quả
trung thực "chưa cấu hình" (KHÔNG giả lập kết quả trong production — mục 6 prompt).
"""
import httpx

from ..core.config import settings
from ..core.exceptions import LLMError

_ENDPOINT = "https://api.tavily.com/search"
_TIMEOUT = httpx.Timeout(20.0)


class WebSearchUnavailable(LLMError):
    """Tavily chưa cấu hình → caller trả thông báo trung thực cho client."""


def is_configured() -> bool:
    return bool(settings.tavily_api_key)


async def search(query: str, max_results: int = 5) -> list[dict]:
    """Trả [{title, url, content, published_date|None, score}].
    published_date có thể thiếu — caller phải trung thực, không bịa ngày."""
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        response = await client.post(
            _ENDPOINT,
            json={
                "api_key": settings.tavily_api_key,
                "query": query,
                "max_results": max_results,
                "include_answer": False,
                "search_depth": "basic",
            },
        )
        response.raise_for_status()
        data = response.json()
    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": (item.get("content") or "")[:500],
            "published_date": item.get("published_date"),   # Tavily trả khi có — có thể None
            "score": item.get("score"),
        }
        for item in data.get("results", [])
    ]
