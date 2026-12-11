"""G2 test — Chat Engine: mock provider (không key), history đa lượt, SSE."""
import json


def test_chat_creates_conversation_and_history(client, admin_headers):
    res = client.post("/chat", json={"message": "Xin chào"}, headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["conversation_id"] == 1
    assert "[MOCK]" in body["answer"]          # mock mode (chưa có key) — rõ ràng, không giả AI thật
    assert body["mock"] is True

    # lịch sử lưu trong PostgreSQL: 2 message (user + assistant)
    detail = client.get("/chat/conversations/1", headers=admin_headers).json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]


def test_multi_turn_same_conversation(client, admin_headers):
    """STATE đa lượt: cùng conversation_id → message count tăng (history được giữ)."""
    r1 = client.post("/chat", json={"message": "câu 1", "conversation_id": None}, headers=admin_headers).json()
    cid = r1["conversation_id"]
    r2 = client.post("/chat", json={"message": "câu 2", "conversation_id": cid}, headers=admin_headers).json()
    assert r2["conversation_id"] == cid
    detail = client.get(f"/chat/conversations/{cid}", headers=admin_headers).json()
    assert len(detail["messages"]) == 4        # 2 user + 2 assistant


def test_conversation_isolation(client, admin_headers, customer_headers):
    """Authorization: customer không thấy conversation của admin (404 — giấu tồn tại)."""
    created = client.post("/chat", json={"message": "bí mật"}, headers=admin_headers).json()
    res = client.get(f"/chat/conversations/{created['conversation_id']}", headers=customer_headers)
    assert res.status_code == 404


def test_chat_stream_sse(client, admin_headers):
    res = client.post("/chat/stream", json={"message": "hello"}, headers=admin_headers)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/event-stream")
    assert "data: " in res.text and "[DONE]" in res.text


def test_list_conversations_only_mine(client, admin_headers, customer_headers):
    client.post("/chat", json={"message": "của admin"}, headers=admin_headers)
    mine = client.get("/chat/conversations", headers=customer_headers).json()
    assert mine == []                          # customer không thấy phiên của admin
