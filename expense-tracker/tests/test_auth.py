"""Test xác thực (Level 5): register / login / JWT / bảo vệ endpoint."""
from tests.conftest import register_and_login


def test_register_and_me(client, auth_headers):
    res = client.get("/auth/me", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["email"] == "an@example.com"
    assert "password_hash" not in body  # tuyệt đối không lộ mật khẩu


def test_register_duplicate_email_400(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    res = client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert res.status_code == 400


def test_register_short_password_422(client):
    res = client.post("/auth/register", json={"email": "c@d.com", "password": "ngan"})
    assert res.status_code == 422  # Pydantic min_length=8 chặn trước service


def test_register_bad_email_422(client):
    res = client.post("/auth/register", json={"email": "khong-phai-email", "password": "password123"})
    assert res.status_code == 422


def test_login_wrong_password_401(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    res = client.post("/auth/login", data={"username": "a@b.com", "password": "sai-roi"})
    assert res.status_code == 401


def test_protected_endpoint_without_token_401(client):
    assert client.get("/expenses").status_code == 401


def test_protected_endpoint_with_garbage_token_401(client):
    res = client.get("/expenses", headers={"Authorization": "Bearer khong-phai-token"})
    assert res.status_code == 401
