"""Test STATE đa lượt (tuần 7): cùng session_id → hội thoại được ghi nhớ."""
import pytest

from ai_shop.api import public_ai


@pytest.fixture(autouse=True)
def clean_sessions():
    """Dọn store giữa các test — module-level dict dùng chung cả module."""
    public_ai._sessions.clear()
    yield
    public_ai._sessions.clear()


def test_session_history_accumulates(client):
    """2 lượt chat cùng session_id → store phải có đủ user+assistant messages."""
    assert client.post("/ai/public/ask", json={"question": "hi", "session_id": "s1"}).status_code == 200
    assert client.post("/ai/public/ask", json={"question": "shop ban gi", "session_id": "s1"}).status_code == 200

    history = public_ai._sessions["s1"]
    assert [m["role"] for m in history] == ["user", "assistant", "user", "assistant"]
    assert history[0]["content"] == "hi"
    assert history[2]["content"] == "shop ban gi"


def test_history_capped_at_max(client):
    """Store chỉ giữ MAX_HISTORY message cuối — context không phình vô hạn."""
    for i in range(6):
        client.post("/ai/public/ask", json={"question": f"cau {i}", "session_id": "s2"})

    history = public_ai._sessions["s2"]
    assert len(history) == public_ai.MAX_HISTORY      # 8 message = 4 lượt cuối


def test_different_sessions_isolated(client):
    client.post("/ai/public/ask", json={"question": "cau a", "session_id": "a"})
    client.post("/ai/public/ask", json={"question": "cau b", "session_id": "b"})

    assert len(public_ai._sessions["a"]) == 2
    assert len(public_ai._sessions["b"]) == 2
    assert all(m["content"] != "cau b" for m in public_ai._sessions["a"])


def test_no_session_id_means_stateless(client):
    """Không gửi session_id → stateless như cũ (không ghi gì vào store)."""
    client.post("/ai/public/ask", json={"question": "hi"})
    assert len(public_ai._sessions) == 0
