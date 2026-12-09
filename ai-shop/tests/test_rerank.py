"""Test RERANKING (tuần 6): bước 2 chấm lại bằng LLM phải ĐỔI THỨ TỰ theo độ liên quan."""
from ai_shop.core import vector
from ai_shop.core.config import settings
from ai_shop.services.document_service import _rerank

CANDIDATES = [
    {"title": "Tài liệu A", "text": "nội dung ít liên quan", "score": 0.92},  # cosine cao nhưng thực ra lệch
    {"title": "Tài liệu B", "text": "chính sách hoàn tiền trong 7 ngày", "score": 0.55},
]


def test_rerank_reorders_by_real_relevance(monkeypatch):
    """Giả lập LLM chấm: A=2/10, B=9/10 → B phải vượt A dù cosine thấp hơn.
    Đây chính là giá trị của reranking: sửa lỗi thứ tự của embedding-only."""
    monkeypatch.setattr(settings, "llm_api_key", "fake")

    import json

    async def fake_chat(messages, tools=None, temperature=0.2):
        return {"content": json.dumps({"scores": [2, 9]})}, None   # (message, usage)

    monkeypatch.setattr("ai_shop.services.document_service.llm.chat", fake_chat)

    import asyncio
    result = asyncio.run(_rerank("hoàn tiền mấy ngày?", CANDIDATES, limit=2))

    assert result[0]["title"] == "Tài liệu B"        # liên quan thật → lên đầu
    assert result[0]["score"] == 0.9                  # 9/10 → 0.9
    assert result[1]["title"] == "Tài liệu A"


def test_rerank_degrades_safely_on_llm_error(monkeypatch):
    """LLM hỏng → giữ đúng thứ tự cosine (degrade an toàn, không raise)."""
    monkeypatch.setattr(settings, "llm_api_key", "fake")

    async def broken_chat(messages, tools=None, temperature=0.2):
        raise RuntimeError("LLM chết")

    monkeypatch.setattr("ai_shop.services.document_service.llm.chat", broken_chat)

    import asyncio
    result = asyncio.run(_rerank("?", CANDIDATES, limit=1))
    assert [c["title"] for c in result] == ["Tài liệu A"]   # thứ tự cosine gốc


def test_vector_search_still_used_when_no_key(client, auth_headers, monkeypatch):
    """Không key → không rerank, rơi về keyword search (đã test ở test_rag) —
    test này chỉ bảo đảm endpoint search-docs không đổi hợp đồng."""
    res = client.post("/ai/search-docs", json={"question": "abc xyz"}, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["mode"].startswith("keyword")
