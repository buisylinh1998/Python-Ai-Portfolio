"""Test bot công khai — không JWT + rate limit (feature chatbot public)."""


def test_public_ask_no_auth_needed(client):
    """Không token vẫn hỏi được — đây là điểm khác biệt so với /ai/ask."""
    res = client.post("/ai/public/ask", json={"question": "alo"})
    assert res.status_code == 200
    body = res.json()
    assert body["debug"]["mode"] in ("llm", "fallback")   # nhánh nào cũng hợp lệ


def test_public_ask_over_limit_returns_429(client):
    """Rate limit: gửi quá 15 request trong 60s → 429 (bảo vệ quota Gemini)."""
    for _ in range(15):
        client.post("/ai/public/ask", json={"question": "hi"})
    res = client.post("/ai/public/ask", json={"question": "vượt hạn mức rồi"})
    assert res.status_code == 429


def test_chat_page_served(client):
    """/ giờ là trang chatbot (trước đây 404)."""
    res = client.get("/", follow_redirects=False)
    assert res.status_code in (200, 307)   # 307 = redirect tới /static/chat.html
    page = client.get("/static/chat.html")
    assert page.status_code == 200
    assert "AI Shop Assistant" in page.text
