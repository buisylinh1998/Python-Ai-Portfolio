"""Test danh mục (Level 4, bài 32): seed mặc định + thêm mới + trùng lặp."""


def test_default_categories_seeded(client, auth_headers):
    res = client.get("/categories", headers=auth_headers)
    assert res.status_code == 200
    names = {c["name"] for c in res.json()}
    assert {"food", "transport", "shopping", "other"} <= names


def test_create_category(client, auth_headers):
    res = client.post("/categories", json={"name": "Education"}, headers=auth_headers)
    assert res.status_code == 201
    assert res.json()["name"] == "education"  # chuẩn hoá chữ thường

    # dùng ngay danh mục mới cho 1 khoản chi
    res = client.post(
        "/expenses",
        json={"amount": 200000, "category": "education", "note": "hoc python"},
        headers=auth_headers,
    )
    assert res.status_code == 201


def test_duplicate_category_400(client, auth_headers):
    client.post("/categories", json={"name": "education"}, headers=auth_headers)
    res = client.post("/categories", json={"name": "education"}, headers=auth_headers)
    assert res.status_code == 400
