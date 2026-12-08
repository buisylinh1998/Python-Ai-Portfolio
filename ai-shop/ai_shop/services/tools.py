"""TOOLS — 'tay chân' của AI Agent (tuần 7: Function Calling).

Mỗi tool = 1 hàm trả JSON số liệu THẬT từ hệ thống. LLM KHÔNG chạy code —
nó chỉ NÓI "tôi muốn chạy tool X với tham số Y" (qua tool_calls của API);
chính server này thực thi và đưa kết quả lại cho LLM diễn giải.

4 tool tương ứng 4 loại câu hỏi kinh doanh trong đề bài:
    get_sales_stats    → "Doanh thu tháng này thay đổi thế nào?"
    get_low_stock      → "Kho nào đang sắp hết hàng?"
    search_products    → "Shop có bán tai nghe không?"
    search_docs        → "Tìm tài liệu hướng dẫn hoàn tiền." (RAG)

Luật: tool chỉ trả DỮ LIỆU (dict JSON), KHÔNG trả câu văn — câu văn là
việc của LLM (hoặc của fallback builder khi không có key).
"""
from __future__ import annotations  # annotation lười — tránh trap method che builtin

from .document_service import DocumentService
from .product_service import ProductService
from .stats_service import StatsService


class AgentTools:
    """Gom 4 tool — khởi tạo 1 lần mỗi request (dùng chung 1 db session)."""

    def __init__(self, db) -> None:
        self.stats = StatsService(db)
        self.products = ProductService(db)
        self.docs = DocumentService(db)

    async def get_sales_stats(self, args: dict) -> dict:
        """Số liệu tổng hợp: doanh thu theo tháng + top bán chạy + tồn kho thấp."""
        return self.stats.summary()

    async def get_low_stock(self, args: dict) -> dict:
        threshold = int(args.get("threshold", 5))
        return {"threshold": threshold, "products": self.stats.low_stock(threshold)}

    async def search_products(self, args: dict) -> dict:
        keyword = str(args.get("keyword", "")).strip()
        items, total = self.products.list(keyword=keyword or None, limit=10)
        return {
            "keyword": keyword,
            "total": total,
            "products": [
                {"id": p.id, "name": p.name, "price": p.price, "stock": p.stock, "category": p.category}
                for p in items
            ],
        }

    async def search_docs(self, args: dict) -> dict:
        query = str(args.get("query", "")).strip()
        result = await self.docs.search(query, limit=3)
        # trả gọn: chỉ title + đoạn trích — để LLM tổng hợp thành câu trả lời có citation
        return {"query": result["query"], "documents": result["items"]}


# Dispatcher: tên tool (LLM chỉ biết tên này) → hàm thực thi
TOOL_RUNNERS = {
    "get_sales_stats": AgentTools.get_sales_stats,
    "get_low_stock": AgentTools.get_low_stock,
    "search_products": AgentTools.search_products,
    "search_docs": AgentTools.search_docs,
}
