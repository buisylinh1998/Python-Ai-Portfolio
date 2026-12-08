"""Test sản phẩm: CRUD + lọc + cache-aside (Redis chết thì vẫn phải chạy!)."""
from ai_shop.core import cache


def test_create_and_detail(client, auth_headers, seeded_products):
    res = client.get("/products/1", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["category"] == "Điện tử"
    assert res.json()["_cache"] == "miss"     # không có Redis → luôn miss, KHÔNG lỗi


def test_detail_cache_hit_when_redis_alive(client, auth_headers, seeded_products, monkeypatch):
    """Giả lập Redis sống (monkeypatch get/set_json trong bộ nhớ) → lần 2 phải HIT."""
    store = {}
    monkeypatch.setattr(cache, "get_json", lambda key: store.get(key))
    monkeypatch.setattr(cache, "set_json", lambda key, value, ttl_seconds=300: store.__setitem__(key, value))

    first = client.get("/products/1", headers=auth_headers).json()
    assert first["_cache"] == "miss"
    second = client.get("/products/1", headers=auth_headers).json()
    assert second["_cache"] == "hit"          # ← cache-aside chạy đúng


def test_update_invalidates_cache(client, auth_headers, seeded_products, monkeypatch):
    """Điểm quan trọng nhất của cache: sau UPDATE phải trả dữ liệu MỚI, không stale."""
    store = {}
    monkeypatch.setattr(cache, "get_json", lambda key: store.get(key))
    monkeypatch.setattr(cache, "set_json", lambda key, value, ttl_seconds=300: store.__setitem__(key, value))

    def fake_delete_prefix(prefix):
        for key in [k for k in store if k.startswith(prefix)]:
            store.pop(key)

    monkeypatch.setattr(cache, "delete_prefix", fake_delete_prefix)

    client.get("/products/1", headers=auth_headers)                      # nạp cache (miss → set)
    client.patch("/products/1", json={"price": 999000}, headers=auth_headers)  # ghi → invalidate
    fresh = client.get("/products/1", headers=auth_headers).json()
    assert fresh["price"] == 999000          # không phải giá cũ trong cache


def test_list_filters_and_pagination(client, auth_headers, seeded_products):
    res = client.get("/products", params={"category": "Điện tử"}, headers=auth_headers)
    assert res.json()["total"] == 2

    res = client.get("/products", params={"keyword": "tai nghe"}, headers=auth_headers)
    assert res.json()["total"] == 1

    res = client.get("/products", params={"max_price": 600000}, headers=auth_headers)
    assert res.json()["total"] == 2          # tai nghe 500k + áo thun 150k

    res = client.get("/products", params={"limit": 2, "offset": 2}, headers=auth_headers)
    page = res.json()
    assert page["total"] == 4 and len(page["items"]) == 2


def test_low_stock(client, auth_headers, seeded_products):
    res = client.get("/products/low-stock", headers=auth_headers)
    names = [p["name"] for p in res.json()]
    assert names == ["Áo thun cotton"]       # duy nhất món stock=3, ít nhất lên trước


def test_update_unknown_category_400(client, auth_headers, seeded_products):
    res = client.patch("/products/1", json={"category": "Vũ trụ"}, headers=auth_headers)
    assert res.status_code == 400
