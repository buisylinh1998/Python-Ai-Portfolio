"""Test COST TRACKING: mỗi câu hỏi AI phải báo số token + ước tính tiền trong debug."""
import pytest

from ai_shop.core.config import settings


def test_ask_reports_token_usage(client, auth_headers, seeded_orders, monkeypatch):
    """Có key (giả lập): tổng token từ usage của provider phải hiện trong debug.tokens."""
    monkeypatch.setattr(settings, "llm_api_key", "fake-key")

    from ai_shop.core import llm as llm_module

    async def fake_chat(messages, tools=None, temperature=0.2):
        # giả lập provider: 100 token input + 20 output (mỗi bước gọi)
        message = {"content": "Tháng 12 doanh thu là 2,400,000đ.", "role": "assistant"}
        return message, {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}

    monkeypatch.setattr(llm_module, "chat", fake_chat)

    res = client.post("/ai/ask", json={"question": "Doanh thu tháng này?"}, headers=auth_headers)
    assert res.status_code == 200
    tokens = res.json()["debug"]["tokens"]
    assert tokens["prompt"] == 100
    assert tokens["completion"] == 20
    assert tokens["total"] == 120
    assert tokens["llm_calls"] == 1
    # cost = (100 × $0.10 + 20 × $0.40) / 1.000.000
    assert tokens["cost_usd_estimate"] == 0.000018


def test_fallback_reports_zero_tokens(client, auth_headers, seeded_orders):
    """Fallback không gọi LLM → token = 0, cost = 0 — nhìn phát biết câu nào tốn tiền."""
    res = client.post("/ai/ask", json={"question": "Doanh thu tháng này?"}, headers=auth_headers)
    tokens = res.json()["debug"]["tokens"]
    assert tokens["total"] == 0
    assert tokens["cost_usd_estimate"] == 0.0
