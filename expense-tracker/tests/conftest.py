"""Fixture dùng chung cho mọi test (Level 4+: app + database riêng mỗi test).

Kỹ thuật quan trọng nhất: create_app(engine) + dependency_overrides[get_db].
→ Mỗi test có app "một bản sao" chạy trên sqlite tạm, KHÔNG đụng MySQL thật.
"""
import os

# Đặt TRƯỚC khi import bất kỳ module của app (config đọc env lúc import)
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test-unused.db")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from expense_tracker.core.database import Base, get_db
from expense_tracker.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """TestClient + database sqlite tạm cho 1 test, có nạp sẵn danh mục mặc định."""
    engine = create_engine(
        f"sqlite:///{tmp_path}/test.db",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)

    app = create_app(app_engine=engine)

    # Audit log của test ghi vào file tạm — không bẩn data/audit.log thật
    monkeypatch.setattr("expense_tracker.api.expense.AUDIT_FILE", tmp_path / "audit.log")

    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # `with` → lifespan chạy: create_all + seed 4 danh mục mặc định
    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    engine.dispose()


def register_and_login(client: TestClient, email: str, password: str = "password123") -> dict:
    """Đăng ký + đăng nhập → headers Authorization sẵn sàng dán vào request."""
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def auth_headers(client):
    return register_and_login(client, "an@example.com")


@pytest.fixture
def auth_headers_2(client):
    """User thứ hai — để test isolation (không thấy dữ liệu của nhau)."""
    return register_and_login(client, "binh@example.com")


@pytest.fixture
def seeded_expenses(client, auth_headers):
    """Chen sẵn vài khoản chi trải 2 tháng cho test thống kê/forecast."""
    headers = auth_headers
    created = []
    data = [
        {"amount": 50000, "category": "food", "note": "an trua", "date": "2026-10-05"},
        {"amount": 200000, "category": "transport", "note": "di lam", "date": "2026-10-20"},
        {"amount": 1200000, "category": "shopping", "note": "ao khoac", "date": "2026-11-03"},
        {"amount": 30000, "category": "food", "note": "ca phe ban be", "date": "2026-11-15"},
    ]
    for item in data:
        res = client.post("/expenses", json=item, headers=headers)
        assert res.status_code == 201, res.text
        created.append(res.json())
    return created
