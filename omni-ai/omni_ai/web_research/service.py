"""WEB RESEARCH SERVICE (G4) — search + crawl + TRUNG THỰC về nguồn.

Yêu cầu mục 6 của prompt được thực thi tại đây:
    - Luôn trả url nguồn; published_date = None khi nguồn không cung cấp
    - KHÔNG BAO GIỜ gán cờ realtime nếu nguồn không xác nhận
Không có TAVILY_API_KEY → trả mode="unavailable" + hướng dẫn (không bịa kết quả).
"""
import logging

from ..core.config import settings
from . import crawler, tavily

logger = logging.getLogger(__name__)


async def research(query: str, max_results: int = 5, crawl_top: int = 1) -> dict:
    """Search → crawl trang đỉnh nhất để lấy nội dung đầy đủ.
    Trả: mode + results[{title, url, snippet, page_text, published_date}]"""
    if not tavily.is_configured():
        return {
            "mode": "unavailable",
            "query": query,
            "results": [],
            "notice": (
                "Chưa cấu hình TAVILY_API_KEY trong .env — không thể tìm Internet thật. "
                "(Mock không giả kết quả tìm kiếm để tránh thông tin sai.)"
            ),
        }

    results = await tavily.search(query, max_results=max_results)
    logger.info("[Research] '%s' → %d kết quả Tavily", query, len(results))

    # crawl trang đáng tin nhất (score cao nhất) để lấy nội dung đầy đủ
    if results and crawl_top > 0:
        try:
            page = await crawler.fetch_and_extract(results[0]["url"])
            results[0]["page_text"] = page["text"][:3000]
            results[0]["title"] = results[0]["title"] or page["title"]
        except Exception as e:
            logger.warning("[Research] crawl %s thất bại: %s", results[0]["url"], e)
            results[0]["page_text"] = ""

    # trung thực về tính thời sự: chỉ đánh dấu khi nguồn CÓ ngày đăng
    for r in results:
        r["is_time_sensitive"] = bool(r.get("published_date"))
    return {"mode": "tavily", "query": query, "results": results}


async def build_citation_context(research_result: dict) -> str:
    """Gói kết quả nghiên cứu thành ngữ cảnh có citation cho LLM (đã bọc untrusted).
    Mỗi nguồn gắn [N] để LLM trích dẫn; ngày đăng chỉ nhắc khi nguồn cung cấp."""
    from ..security.guardrails import wrap_untrusted

    blocks = []
    for i, r in enumerate(research_result.get("results", []), 1):
        date_part = f" (ngày đăng: {r['published_date']})" if r.get("published_date") else \
                    " (nguồn không cung cấp ngày đăng — không khẳng định tính thời sự)"
        body = wrap_untrusted(r.get("page_text") or r.get("content", ""), f"nguon{i}")
        blocks.append(f"[{i}] {r['title']}{date_part}\nURL: {r['url']}\n{body}")
    return "\n\n".join(blocks)
