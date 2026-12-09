"""MCP SERVER — expose 5 tool của AI Shop qua chuẩn MCP (checklist item 5).

MCP (Model Context Protocol) là giao thức mở để MỌI AI client (Claude Desktop,
Cursor, agent khác...) "mượn" tool của bạn mà không cần viết code tích hợp.
Trước đây: tool chỉ nằm trong TOOL_RUNNERS — chỉ agent nội bộ dùng được.
Với MCP: đăng ký 1 lần → client nào nói được MCP đều gọi.

Chạy (stdio — cho Claude Desktop / MCP client):
    cd ai-shop && python mcp_server.py

Cấu hình Claude Desktop (claude_desktop_config.json):
    "ai-shop": {
        "command": "python",
        "args": ["/du/dan/ai-shop/mcp_server.py"],
        "env": {"DATABASE_URL": "mysql+pymysql://expense:expense@localhost:3306/expensedb?charset=utf8mb4"}
    }

Phân biệt vai trò (điều hay nhất của kiến trúc này):
    - TOOL_RUNNERS (tools.py)  : "tay" của AGENT NỘI BỘ — agent tự gọi khi trả lời
    - mcp_server.py            : "tay" cho AI CLIENT NGOÀI — Claude/Cursor gọi vào shop mình
    Cùng logic nghiệp vụ, hai cổng ra. MCP server NÉN GUARDRAILS + auth cho production
    (mcp client thường đã là "con người" điều khiển — Claude Desktop).
"""
import asyncio
import sys
from pathlib import Path

# cho phép chạy trực tiếp: python mcp_server.py
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.fastmcp import FastMCP

from ai_shop.core.database import Base, SessionLocal, engine
from ai_shop.models import Category  # noqa: F401 — import để metadata đủ bảng
from ai_shop.repositories import CategoryRepository
from ai_shop.services.document_service import DocumentService
from ai_shop.services.stats_service import StatsService

mcp = FastMCP("ai-shop")


def _db():
    """Mỗi lần gọi tool = 1 session (MCP server không có request scope như FastAPI)."""
    return SessionLocal()


@mcp.tool()
def get_sales_stats() -> dict:
    """Số liệu tổng hợp cửa hàng: doanh thu theo tháng, sản phẩm bán chạy, tồn kho thấp."""
    db = _db()
    try:
        return StatsService(db).summary()
    finally:
        db.close()


@mcp.tool()
def get_low_stock(threshold: int = 5) -> dict:
    """Danh sách sản phẩm sắp hết hàng (tồn kho <= threshold)."""
    db = _db()
    try:
        return {"threshold": threshold, "products": StatsService(db).low_stock(threshold)}
    finally:
        db.close()


@mcp.tool()
def search_products(keyword: str) -> dict:
    """Tìm sản phẩm theo từ khoá trong tên, kèm giá + tồn kho."""
    db = _db()
    try:
        from ai_shop.services.product_service import ProductService
        items, total = ProductService(db).list(keyword=keyword, limit=10)
        return {
            "keyword": keyword,
            "total": total,
            "products": [
                {"id": p.id, "name": p.name, "price": p.price, "stock": p.stock, "category": p.category}
                for p in items
            ],
        }
    finally:
        db.close()


@mcp.tool()
async def search_docs(query: str, limit: int = 3) -> dict:
    """Tìm kiếm trong tài liệu nội bộ (chính sách hoàn tiền, vận chuyển...) — RAG retrieval."""
    db = _db()
    try:
        return await DocumentService(db).search(query, limit=limit)
    finally:
        db.close()


@mcp.tool()
def seed_database() -> str:
    """Tạo bảng + nạp danh mục mặc định (dùng 1 lần khi trỏ tới database mới)."""
    Base.metadata.create_all(engine)
    db = _db()
    try:
        CategoryRepository(db).seed_defaults()
    finally:
        db.close()
    return "Đã tạo bảng + nạp danh mục mặc định"


if __name__ == "__main__":
    # stdio transport — chuẩn để Claude Desktop/MCP client khởi động server này
    mcp.run(transport="stdio")
