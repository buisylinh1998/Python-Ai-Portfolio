"""Test tính năng Ngân sách tháng — feature đầu tiên mở rộng kiến trúc có sẵn."""


def _create_budget(client, headers, month="2026-12", amount=5_000_000):
    return client.post("/budgets", json={"month": month, "amount": amount}, headers=headers)


def test_create_budget(client, auth_headers):
    res = _create_budget(client, auth_headers)
    assert res.status_code == 201
    body = res.json()
    assert body["month"] == "2026-12"
    assert body["amount"] == 5_000_000


def test_duplicate_month_400(client, auth_headers):
    _create_budget(client, auth_headers, month="2026-12")
    res = _create_budget(client, auth_headers, month="2026-12")
    assert res.status_code == 400
    assert "PUT" in res.json()["detail"]  # lỗi dẫn đường sang endpoint sửa


def test_put_updates_amount(client, auth_headers):
    _create_budget(client, auth_headers, month="2026-12", amount=5_000_000)
    res = client.put("/budgets/2026-12", json={"amount": 6_000_000}, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["amount"] == 6_000_000


def test_put_missing_month_404(client, auth_headers):
    res = client.put("/budgets/2099-01", json={"amount": 1_000}, headers=auth_headers)
    assert res.status_code == 404


def test_put_invalid_month_400(client, auth_headers):
    # tháng 13 — schema PUT không chặn (month nằm trong path) → service chặn → 400
    res = client.put("/budgets/2026-13", json={"amount": 1_000}, headers=auth_headers)
    assert res.status_code == 400


def test_status_math(client, auth_headers, seeded_expenses):
    """Toán cộng trừ: chi tháng 2026-11 = 1.200.000 + 30.000 = 1.230.000
    Ngân sách 2.000.000 → còn 770.000, đã dùng 61.5%."""
    _create_budget(client, auth_headers, month="2026-11", amount=2_000_000)
    res = client.get("/budgets/status", params={"month": "2026-11"}, headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["budget"] == 2_000_000
    assert body["spent"] == 1_230_000          # từ ExpenseService.stats — không tính lại
    assert body["remaining"] == 770_000
    assert body["percent"] == 61.5


def test_status_overspent_percent_over_100(client, auth_headers, seeded_expenses):
    _create_budget(client, auth_headers, month="2026-11", amount=1_000_000)
    body = client.get("/budgets/status", params={"month": "2026-11"}, headers=auth_headers).json()
    assert body["remaining"] < 0               # âm = vượt ngân sách
    assert body["percent"] == 123.0            # % vẫn báo đúng, dù > 100


def test_status_without_budget_404(client, auth_headers, seeded_expenses):
    res = client.get("/budgets/status", params={"month": "2026-11"}, headers=auth_headers)
    assert res.status_code == 404


def test_status_invalid_month_400(client, auth_headers):
    res = client.get("/budgets/status", params={"month": "2026-13"}, headers=auth_headers)
    assert res.status_code == 400  # schema bắt dạng OK nhưng tháng 13 → service


def test_user_isolation(client, auth_headers, auth_headers_2):
    """User 2 không nhìn thấy/thđặt sang ngân sách của user 1."""
    _create_budget(client, auth_headers, month="2026-12")
    res = client.get("/budgets/status", params={"month": "2026-12"}, headers=auth_headers_2)
    assert res.status_code == 404
    assert client.get("/budgets", headers=auth_headers_2).json() == []


def test_list_budgets(client, auth_headers):
    _create_budget(client, auth_headers, month="2026-12")
    _create_budget(client, auth_headers, month="2026-11", amount=3_000_000)
    res = client.get("/budgets", headers=auth_headers)
    assert res.status_code == 200
    months = [b["month"] for b in res.json()]
    assert months == ["2026-12", "2026-11"]    # mới nhất lên đầu (order month desc)
