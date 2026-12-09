"""Test HUMAN APPROVAL (tuần 7): tool ghi dữ liệu PHẢI chờ con người duyệt."""
import pytest


@pytest.fixture
def discount_request(client, auth_headers, seeded_products):
    res = client.post(
        "/ai/ask",
        json={"question": "Giam gia 20% cho san pham 1"},
        headers=auth_headers,
    )
    assert res.status_code == 200
    return res.json()


def test_discount_goes_to_pending_approval(client, auth_headers, seeded_products, discount_request):
    """Agent KHÔNG tự thực thi tool ghi dữ liệu — trả phiếu chờ duyệt."""
    body = discount_request
    assert body["pending_approval"] is not None
    assert body["pending_approval"]["tool"] == "apply_discount"
    assert body["pending_approval"]["args"]["percent"] == 20
    assert "CHỜ DUYỆT" in body["answer"]

    # giá CHƯA đổi — tool chưa chạy
    assert client.get("/products/1", headers=auth_headers).json()["price"] == 500000


def test_approve_executes_tool(client, auth_headers, seeded_products, discount_request):
    approval_id = discount_request["pending_approval"]["approval_id"]
    res = client.post(f"/ai/approvals/{approval_id}/approve", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "approved"
    assert body["old_price"] == 500000
    assert body["new_price"] == 400000     # 500k giảm 20%

    assert client.get("/products/1", headers=auth_headers).json()["price"] == 400000


def test_approve_twice_404(client, auth_headers, seeded_products, discount_request):
    """Phiếu đã duyệt là đã pop — duyệt lại phải 404 (không chạy tool 2 lần)."""
    approval_id = discount_request["pending_approval"]["approval_id"]
    assert client.post(f"/ai/approvals/{approval_id}/approve", headers=auth_headers).status_code == 200
    assert client.post(f"/ai/approvals/{approval_id}/approve", headers=auth_headers).status_code == 404


def test_reject_discards_request(client, auth_headers, seeded_products, discount_request):
    approval_id = discount_request["pending_approval"]["approval_id"]
    res = client.post(f"/ai/approvals/{approval_id}/reject", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "rejected"
    # giá không đổi sau khi từ chối
    assert client.get("/products/1", headers=auth_headers).json()["price"] == 500000
