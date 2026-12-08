"""Test CRUD + phân trang/lọc/sắp + thống kê + Authorization (Level 3-5)."""
from tests.conftest import register_and_login

SAMPLE = {"amount": 50000, "category": "food", "note": "com trua"}


def test_create_returns_201_with_category_name(client, auth_headers):
    res = client.post("/expenses", json=SAMPLE, headers=auth_headers)
    assert res.status_code == 201
    body = res.json()
    assert body["id"] == 1
    assert body["category"] == "food"  # client nhận TÊN, không phải category_id
    assert body["date"]  # server tự điền hôm nay


def test_create_unknown_category_400(client, auth_headers):
    res = client.post("/expenses", json={**SAMPLE, "category": "vedef"}, headers=auth_headers)
    assert res.status_code == 400
    assert "không tồn tại" in res.json()["detail"]


def test_negative_amount_422(client, auth_headers):
    res = client.post("/expenses", json={**SAMPLE, "amount": -5}, headers=auth_headers)
    assert res.status_code == 422


def test_payment_method_roundtrip(client, auth_headers):
    """payment_method đi đủ vòng đời: tạo → trả ra → sửa PATCH → trả ra."""
    res = client.post(
        "/expenses",
        json={**SAMPLE, "payment_method": "chuyen khoan"},
        headers=auth_headers,
    )
    assert res.status_code == 201
    assert res.json()["payment_method"] == "chuyen khoan"

    expense_id = res.json()["id"]
    res = client.patch(
        f"/expenses/{expense_id}",
        json={"payment_method": "tien mat"},
        headers=auth_headers,
    )
    assert res.status_code == 200
    assert res.json()["payment_method"] == "tien mat"


def test_payment_method_defaults_to_empty(client, auth_headers):
    res = client.post("/expenses", json=SAMPLE, headers=auth_headers)
    assert res.json()["payment_method"] == ""  # bỏ trống vẫn hợp lệ


def test_pagination_and_total(client, auth_headers, seeded_expenses):
    res = client.get("/expenses", params={"limit": 2, "offset": 0}, headers=auth_headers)
    assert res.status_code == 200
    page = res.json()
    assert page["total"] == 4
    assert len(page["items"]) == 2
    assert page["limit"] == 2 and page["offset"] == 0
    # trang 2 không trùng trang 1
    page2 = client.get("/expenses", params={"limit": 2, "offset": 2}, headers=auth_headers).json()
    assert {i["id"] for i in page2["items"]}.isdisjoint({i["id"] for i in page["items"]})


def test_filter_category_and_amount(client, auth_headers, seeded_expenses):
    res = client.get("/expenses", params={"category": "food"}, headers=auth_headers)
    assert [e["category"] for e in res.json()["items"]] == ["food", "food"]

    res = client.get("/expenses", params={"min_amount": 100000}, headers=auth_headers)
    assert res.json()["total"] == 2  # xe đi làm 200k + áo khoác 1.2tr (2 khoản ≥ 100k)

    res = client.get("/expenses", params={"min_amount": 1000000}, headers=auth_headers)
    assert res.json()["total"] == 1  # chỉ chiếc áo khoác 1.2 triệu


def test_sort_by_amount_asc(client, auth_headers, seeded_expenses):
    res = client.get("/expenses", params={"sort_by": "amount", "order": "asc"}, headers=auth_headers)
    amounts = [e["amount"] for e in res.json()["items"]]
    assert amounts == sorted(amounts)


def test_get_update_delete(client, auth_headers, seeded_expenses):
    detail = client.get("/expenses/1", headers=auth_headers)
    assert detail.status_code == 200

    patch = client.patch("/expenses/1", json={"note": "da sua"}, headers=auth_headers)
    assert patch.json()["note"] == "da sua"
    assert patch.json()["amount"] == 50000  # không gửi amount → giữ nguyên

    deleted = client.delete("/expenses/1", headers=auth_headers)
    assert deleted.status_code == 200
    assert client.get("/expenses/1", headers=auth_headers).status_code == 404


def test_put_requires_amount_and_category(client, auth_headers, seeded_expenses):
    res = client.put("/expenses/1", json={"note": "sua het"}, headers=auth_headers)
    # Schema PUT có amount + category bắt buộc → thiếu trường bị Pydantic trả 422
    assert res.status_code == 422

    res = client.put("/expenses/1", json={"amount": 60000, "category": "transport"}, headers=auth_headers)
    body = res.json()
    assert body["amount"] == 60000
    assert body["category"] == "transport"


def test_user_isolation(client, auth_headers, auth_headers_2):
    """Authorization (bài 41): user 2 KHÔNG thấy/sửa được expense của user 1."""
    created = client.post("/expenses", json=SAMPLE, headers=auth_headers).json()

    assert client.get(f"/expenses/{created['id']}", headers=auth_headers_2).status_code == 404
    assert client.get("/expenses", headers=auth_headers_2).json()["total"] == 0
    assert client.delete(f"/expenses/{created['id']}", headers=auth_headers_2).status_code == 404


def test_stats_and_monthly(client, auth_headers, seeded_expenses):
    stats = client.get("/expenses/stats", headers=auth_headers).json()
    assert stats["count"] == 4
    assert stats["total"] == 1480000

    october = client.get("/expenses/stats", params={"month": "2026-10"}, headers=auth_headers).json()
    assert october["total"] == 250000
    assert october["by_category"] == {"food": 50000, "transport": 200000}

    monthly = client.get("/expenses/monthly", headers=auth_headers).json()
    assert monthly == {"2026-10": 250000, "2026-11": 1230000}
