"""Test đơn hàng — TRÂN TIM: transaction + trừ kho + giá server tính."""


def test_create_order_decrements_stock(client, auth_headers, seeded_products):
    """Mua 3 tai nghe (stock 50) → sau đơn hàng stock phải còn 47."""
    res = client.post("/orders", headers=auth_headers, json={
        "items": [{"product_id": 1, "quantity": 3}]
    })
    assert res.status_code == 201
    body = res.json()
    assert body["total"] == 1_500_000            # server tính: 3 × 500.000 (giá DB)
    assert len(body["items"]) == 1
    assert body["items"][0]["unit_price"] == 500000

    product = client.get("/products/1", headers=auth_headers).json()
    assert product["stock"] == 47                # TRỪ KHO đúng


def test_insufficient_stock_400_and_no_partial_write(client, auth_headers, seeded_products):
    """Mua vượt tồn kho → 400 VÀ kho phải nguyên vẹn (không trừ nửa chừng).
    Đây là bằng chứng TRANSACTION hoạt động: không có 'đơn ảo, kho mất'."""
    stock_before = client.get("/products/3", headers=auth_headers).json()["stock"]  # 10

    res = client.post("/orders", headers=auth_headers, json={
        "items": [{"product_id": 3, "quantity": 99}]
    })
    assert res.status_code == 400
    assert "không đủ" in res.json()["detail"]

    stock_after = client.get("/products/3", headers=auth_headers).json()["stock"]
    assert stock_after == stock_before           # ← không bị trừ nào


def test_unknown_product_404(client, auth_headers, seeded_products):
    res = client.post("/orders", headers=auth_headers, json={
        "items": [{"product_id": 999, "quantity": 1}]
    })
    assert res.status_code == 404


def test_user_isolation(client, auth_headers, auth_headers_2, seeded_orders):
    """User 2 không thấy/sửa được đơn của user 1."""
    assert client.get("/orders/1", headers=auth_headers_2).status_code == 404
    assert client.get("/orders", headers=auth_headers_2).json() == []


def test_stats_after_orders(client, auth_headers, seeded_orders):
    """Thống kê từ đơn thật: tai nghe bán 5 chiếc = top 1; doanh thu = 2.000.000."""
    res = client.get("/stats/summary", headers=auth_headers)
    assert res.status_code == 200
    summary = res.json()
    # Toán: đơn 1 = 3×500k + 1×2.5tr = 4tr; đơn 2 = 2×500k = 1tr → tổng 5tr
    assert summary["revenue_by_month"][0]["revenue"] == 5_000_000

    top = summary["top_products"][0]
    assert top["product"] == "Tai nghe Bluetooth"
    assert top["quantity_sold"] == 5

    assert any(p["name"] == "Áo thun cotton" for p in summary["low_stock"])
