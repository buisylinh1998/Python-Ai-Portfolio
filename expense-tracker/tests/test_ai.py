"""Test Level 6 — AI: hỏi đáp fallback, forecast, tìm kiếm, isolation LLM."""
from types import SimpleNamespace

from expense_tracker.services import ai_service as ai_module


def test_ask_fallback_without_key(client, auth_headers, seeded_expenses):
    """Không cấu hình LLM_API_KEY → trả lời bằng khuôn mẫu, NHƯNG số liệu vẫn thật."""
    res = client.post(
        "/ai/ask",
        json={"question": "Tháng này tôi tiêu nhiều tiền nhất vào đâu?"},
        headers=auth_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "fallback"
    assert "shopping" in body["answer"]      # mục cao nhất (1.200.000đ)
    assert body["analysis"]["total"] == 1480000  # số liệu từ database


def test_ask_with_llm_mocked(client, auth_headers, seeded_expenses, monkeypatch):
    """Có key (giả lập): LLM được gọi với số liệu thật nhúng trong prompt."""
    captured = {}

    def fake_call_llm(self, question, analysis):
        captured["question"] = question
        captured["analysis"] = analysis
        return "Bạn tiêu nhiều nhất vào shopping."

    monkeypatch.setattr(ai_module.settings, "llm_api_key", "fake-key")
    monkeypatch.setattr(ai_module.AiService, "_call_llm", fake_call_llm)

    res = client.post("/ai/ask", json={"question": "Tôi tiêu gì nhiều nhất?"}, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["source"] == "llm"
    assert captured["analysis"]["by_category"]["shopping"] == 1200000  # DB → prompt


def test_ask_bad_month_400(client, auth_headers):
    res = client.post(
        "/ai/ask",
        json={"question": "?", "month": "thang-nay"},
        headers=auth_headers,
    )
    assert res.status_code == 400


def test_forecast(client, auth_headers, seeded_expenses):
    """Dự đoán = trung bình 2 tháng có dữ liệu: (250000 + 1230000) / 2 = 740000."""
    res = client.get("/ai/forecast", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["next_month"] == "2026-12"
    assert body["total_estimate"] == 740000
    assert body["by_category"]["shopping"] == 600000  # 1200000 / 2 tháng


def test_forecast_without_data_400(client, auth_headers):
    res = client.get("/ai/forecast", headers=auth_headers)
    assert res.status_code == 400


def test_search_keyword_fallback(client, auth_headers, seeded_expenses):
    """Không có key: tìm từ khoá thô (chứng minh fallback hoạt động)."""
    monkey_settings = SimpleNamespace(llm_api_key="", llm_base_url="", llm_model="")
    original = ai_module.settings
    ai_module.settings = monkey_settings
    try:
        res = client.post("/ai/search", json={"query": "ca phe"}, headers=auth_headers)
    finally:
        ai_module.settings = original

    assert res.status_code == 200
    body = res.json()
    assert body["mode"].startswith("keyword")
    assert len(body["items"]) == 1
    assert body["items"][0]["note"] == "ca phe ban be"


def test_search_semantic_with_mocked_embeddings(client, auth_headers, seeded_expenses, monkeypatch):
    """Có key (giả lập embeddings): vector giống nhau nhất phải đứng đầu."""
    monkeypatch.setattr(ai_module.settings, "llm_api_key", "fake-key")

    def fake_embed(self, texts):
        # query = texts[0]; cho note "ao khoac" giống query nhất, còn lại không liên quan
        vectors = {"(query)": [1.0, 0.0], "an trua": [0.0, 1.0], "di lam": [0.0, 1.0],
                   "ao khoac": [1.0, 0.0], "ca phe ban be": [0.0, 1.0]}
        import numpy as np
        return np.array([vectors[t] if t in vectors else vectors["(query)"] for t in texts], dtype=float)

    monkeypatch.setattr(ai_module.AiService, "_embed", fake_embed)

    res = client.post("/ai/search", json={"query": "quan ao"}, headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["mode"].startswith("semantic")
    assert body["items"][0]["note"] == "ao khoac"
    assert body["items"][0]["score"] == 1.0


def test_ai_isolated_per_user(client, auth_headers, auth_headers_2):
    """AI của user 2 không được nhìn thấy dữ liệu user 1."""
    res = client.post("/ai/ask", json={"question": "Tôi chi bao nhiêu?"}, headers=auth_headers_2)
    assert res.json()["analysis"]["count"] == 0
