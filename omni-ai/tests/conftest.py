"""Fixture dùng chung — pattern ai-shop: app + sqlite tạm mỗi test.

G1 chạy test KHÔNG cần PostgreSQL/Redis đang bật: DATABASE_URL bị ép sqlite
trong bộ nhớ; test tích hợp với PostgreSQL thật chạy riêng qua docker compose
(README — phần "Kiểm thử tích hợp").
"""
import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"   # global engine không được dùng trong test
os.environ["JWT_SECRET"] = "test-secret-32-bytes-dep-du-cho-hmac-sha256"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from omni_ai.core.database import Base, get_db
from omni_ai.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path}/test.db",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    app = create_app(app_engine=engine)

    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:   # `with` → lifespan chạy
        yield c

    app.dependency_overrides.clear()
    engine.dispose()


def register_and_login(client, email="an@example.com", password="password123") -> dict:
    """User ĐẦU TIÊN đăng ký trong mỗi test = admin (bootstrap RBAC)."""
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    return register_and_login(client, "admin@example.com")


@pytest.fixture
def customer_headers(client, admin_headers):
    """User thứ hai = customer (vì admin@example.com đã chiếm vị trí đầu)."""
    return register_and_login(client, "binh@example.com")
