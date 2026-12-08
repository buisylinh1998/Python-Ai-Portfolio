"""Test xác thực — JWT (giống expense-tracker, giữ làm nền)."""
from tests.conftest import register_and_login


def test_register_login_me(client, auth_headers):
    res = client.get("/auth/me", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["email"] == "an@example.com"
    assert "password_hash" not in res.json()


def test_register_duplicate_400(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    res = client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert res.status_code == 400


def test_login_wrong_password_401(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    res = client.post("/auth/login", data={"username": "a@b.com", "password": "sai-roi"})
    assert res.status_code == 401


def test_protected_without_token_401(client):
    assert client.get("/products").status_code == 401
