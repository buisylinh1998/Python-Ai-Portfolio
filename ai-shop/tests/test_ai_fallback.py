"""Test AI Agent (fallback mode) — không cần LLM_API_KEY.

Kiểm chứng 2 điều từ đề bài:
1. Agent chọn đúng TOOL cho đúng loại câu hỏi (thấy qua tool_trace)
2. Số liệu trong câu trả lời là số THẬT từ MySQL, không phải AI bịa

Lưu ý: câu hỏi test vừa có dấu vừa không dấu — routing phải xử lý được cả hai
(người dùng Việt rất hay gõ không dấu)."""
import pytest

from ai_shop.core.config import settings


def test_ask_routes_to_sales_stats(client, auth_headers, seeded_orders):
    """"Bán chạy" (không dấu) → tool get_sales_stats → câu trả lời chứa sản phẩm thật."""
    res = client.post("/ai/ask", json={"question": "San pham nao ban chay nhat?"}, headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["tool_trace"][0]["tool"] == "get_sales_stats"
    assert "Tai nghe Bluetooth" in body["answer"]          # số thật từ seeded_orders


def test_ask_routes_to_sales_stats_with_accents(client, auth_headers, seeded_orders):
    res = client.post("/ai/ask", json={"question": "Doanh thu tháng này thay đổi thế nào?"}, headers=auth_headers)
    body = res.json()
    assert body["tool_trace"][0]["tool"] == "get_sales_stats"
    assert "5,000,000" in body["answer"]                   # tổng doanh thu thật (3×500k + 2.5tr + 1tr)


def test_ask_routes_to_low_stock(client, auth_headers, seeded_products):
    res = client.post("/ai/ask", json={"question": "Kho nào đang sắp hết hàng?"}, headers=auth_headers)
    body = res.json()
    assert body["tool_trace"][0]["tool"] == "get_low_stock"
    assert "Áo thun cotton" in body["answer"]              # món stock=3 phải được nêu


def test_ask_routes_to_docs(client, auth_headers, seeded_documents):
    res = client.post("/ai/ask", json={"question": "Chính sách hoàn tiền thế nào?"}, headers=auth_headers)
    body = res.json()
    assert body["tool_trace"][0]["tool"] == "search_docs"
    assert "hoàn tiền" in body["answer"]                   # nội dung tài liệu thật
    assert any(s["ref"] == "Chính sách hoàn tiền" for s in body["sources"])  # citation nguồn


def test_ask_routes_to_product_search(client, auth_headers, seeded_products):
    res = client.post("/ai/ask", json={"question": "tai nghe giá bao nhiêu"}, headers=auth_headers)
    body = res.json()
    assert body["tool_trace"][0]["tool"] == "search_products"
    assert "Tai nghe Bluetooth" in body["answer"]


def test_agent_uses_llm_branch_when_key_set(client, auth_headers, seeded_orders, monkeypatch):
    """Có key (giả lập): agent phải đi nhánh LLM — chặn llm.chat để chứng minh
    nó từng cố gọi (không tốn tiền thật), lỗi thì rơi về fallback an toàn."""
    monkeypatch.setattr(settings, "llm_api_key", "fake-key-for-test")

    from ai_shop.core import llm as llm_module

    calls = {}

    async def fake_chat(messages, tools=None, temperature=0.2):
        calls["messages"] = messages
        calls["tools"] = tools
        raise RuntimeError("chặn chủ động — chỉ chứng minh luồng LLM được gọi")
        # chat() giờ trả tuple (message, usage) — raise trước nên không cần return

    monkeypatch.setattr(llm_module, "chat", fake_chat)

    res = client.post("/ai/ask", json={"question": "Doanh thu tháng này?"}, headers=auth_headers)
    # LLM bị chặn → agent bắt lỗi → rơi về fallback (vẫn trả 200 + số thật)
    assert res.status_code == 200
    assert calls["tools"] is not None          # đã gửi TOOL_SCHEMAS cho LLM (function calling bật)
    assert any(t["tool"] == "get_sales_stats" for t in res.json()["tool_trace"])


# fixture: tài liệu nội bộ cho test docs
@pytest.fixture
def seeded_documents(client, auth_headers):
    headers = auth_headers
    res = client.post("/documents", headers=headers, json={
        "title": "Chính sách hoàn tiền",
        "content": (
            "Chính sách hoàn tiền nội bộ:\n"
            "1. Khách hàng được hoàn tiền 100% trong vòng 7 ngày kể từ ngày nhận hàng.\n"
            "2. Sản phẩm phải còn nguyên tem mác, chưa qua sử dụng.\n"
            "3. Hoàn tiền qua chuyển khoản trong 3-5 ngày làm việc sau khi duyệt.\n"
            "4. Sản phẩm lỗi từ nhà sản xuất: hoàn tiền bất kể thời gian trong 30 ngày."
        ),
    })
    assert res.status_code == 201, res.text
    return res.json()
