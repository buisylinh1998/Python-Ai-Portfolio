"""G8 test — Memory: preferences + facts + chat NHỚ context đa phiên."""
from omni_ai.llm.mock import MockProvider


def test_preferences_crud(client, admin_headers):
    res = client.put("/memory/preferences/language", json={"key": "language", "value": "tieng Viet"}, headers=admin_headers)
    assert res.status_code == 200

    memory = client.get("/memory", headers=admin_headers).json()
    assert memory["preferences"]["language"] == "tieng Viet"

    assert client.delete("/memory/preferences/language", headers=admin_headers).status_code == 200
    assert "language" not in client.get("/memory", headers=admin_headers).json()["preferences"]


def test_preferences_isolation(client, admin_headers, customer_headers):
    client.put("/memory/preferences/style", json={"key": "style", "value": "ngan gon"}, headers=admin_headers)
    memory = client.get("/memory", headers=customer_headers).json()
    assert "style" not in memory["preferences"]     # user 2 không thấy pref của admin


def test_facts_crud_and_isolation(client, admin_headers, customer_headers):
    created = client.post("/memory/facts", json={"content": "Toi ten Nam"}, headers=admin_headers).json()
    assert created["id"]

    mine = client.get("/memory", headers=admin_headers).json()["facts"]
    assert any(f["content"] == "Toi ten Nam" for f in mine)

    theirs = client.get("/memory", headers=customer_headers).json()["facts"]
    assert theirs == []                              # isolation

    assert client.delete(f"/memory/facts/{created['id']}", headers=customer_headers).status_code == 404


def test_chat_receives_memory_context(client, admin_headers):
    """CHỨNG MINH G8×G2: set preference + fact → chat → system message Gemini nhận
    được PHẢI chứa memory context (soi qua MockProvider.last_messages)."""
    client.put("/memory/preferences/language", json={"key": "language", "value": "tieng Viet"}, headers=admin_headers)
    client.post("/memory/facts", json={"content": "Ten toi la Nam"}, headers=admin_headers)

    client.post("/chat", json={"message": "chao ban"}, headers=admin_headers)

    sent = MockProvider.last_messages
    system_texts = " ".join(m["content"] for m in sent if m["role"] == "system")
    assert "language=tieng Viet" in system_texts
    assert "Ten toi la Nam" in system_texts
    # và system đứng TRƯỚC các message user
    assert sent[0]["role"] == "system"
