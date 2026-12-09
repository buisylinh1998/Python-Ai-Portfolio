"""Test MCP server (checklist item 5): 5 tool của shop phải được đăng ký qua chuẩn MCP.

Không chạy server thật (stdio) — chỉ kiểm tra registry tool của FastMCP,
đủ chứng minh "tools của shop giờ expose được cho AI client ngoài".
"""
import asyncio

from mcp_server import mcp

EXPECTED_TOOLS = {
    "get_sales_stats",
    "get_low_stock",
    "search_products",
    "search_docs",
    "seed_database",
}


def test_mcp_server_has_all_shop_tools():
    tools = asyncio.run(mcp.list_tools())
    names = {t.name for t in tools}
    missing = EXPECTED_TOOLS - names
    assert not missing, f"MCP server thiếu tools: {missing}"


def test_mcp_tool_has_description_for_llm():
    """LLM client đọc description để quyết định gọi tool nào — không được để trống."""
    tools = asyncio.run(mcp.list_tools())
    for tool in tools:
        assert tool.description, f"Tool {tool.name} thiếu description"
