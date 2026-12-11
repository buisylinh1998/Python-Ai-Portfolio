"""G1 test — Auth + RBAC."""
from tests.conftest import register_and_login


def test_register_first_user_is_admin(client, admin_headers):
    res = client.get("/auth/me", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["role"] == "admin"
    assert "password_hash" not in body


def test_second_user_is_customer(client, admin_headers, customer_headers):
    res = client.get("/auth/me", headers=customer_headers)
    assert res.json()["role"] == "customer"


def test_register_duplicate_400(client):
    # test tự chứa: DB test mới tinh → lần 1 là 201, lần 2 mới là 400
    assert client.post(
        "/auth/register", json={"email": "an@example.com", "password": "password123"}
    ).status_code == 201
    res = client.post("/auth/register", json={"email": "an@example.com", "password": "password123"})
    assert res.status_code == 400


def test_register_bad_email_422(client):
    res = client.post("/auth/register", json={"email": "khong-phai-email", "password": "password123"})
    assert res.status_code == 422


def test_login_wrong_password_401(client, admin_headers):
    res = client.post("/auth/login", data={"username": "admin@example.com", "password": "sai-roi"})
    assert res.status_code == 401


def test_protected_without_token_401(client):
    assert client.get("/auth/me").status_code == 401


# ---- RBAC (phân quyền) ----

def test_admin_ping_ok_for_admin(client, admin_headers):
    assert client.get("/auth/admin/ping", headers=admin_headers).status_code == 200


def test_admin_ping_403_for_customer(client, admin_headers, customer_headers):
    res = client.get("/auth/admin/ping", headers=customer_headers)
    assert res.status_code == 403
    assert "admin" in res.json()["detail"]


def test_list_users_admin_only(client, admin_headers, customer_headers):
    assert client.get("/auth/admin/users", headers=admin_headers).status_code == 200
    assert client.get("/auth/admin/users", headers=customer_headers).status_code == 403


def test_admin_cannot_delete_self(client, admin_headers):
    me_id = client.get("/auth/me", headers=admin_headers).json()["id"]
    res = client.delete(f"/auth/admin/users/{me_id}", headers=admin_headers)
    assert res.status_code == 403


def test_admin_deletes_customer(client, admin_headers, customer_headers):
    customer_id = client.get("/auth/me", headers=customer_headers).json()["id"]
    assert client.delete(f"/auth/admin/users/{customer_id}", headers=admin_headers).status_code == 204
    # user bị xoá → token cũ không còn hợp lệ (user không tồn tại) → 401
    assert client.get("/auth/me", headers=customer_headers).status_code == 401
