"""Fixture dùng chung — app + sqlite tạm mỗi test (kỹ thuật expense-tracker giữ nguyên).

ĐIỀU KHÁC BIỆT đáng chú ý của bộ test này: KHÔNG cần Redis/Qdrant/LLM đang chạy.
- Redis chết → core/cache.py nuốt lỗi, coi như cache miss → test vẫn xanh
- Qdrant/LLM không key → services rẽ nhánh fallback → test vẫn xanh
Đó chính là bằng chứng thiết kế "hạ tầng phụ chết, app không chết".
"""
import os

os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test-unused.db")

# QUAN TRỌNG: gán THẬT (không setdefault) để ĐÈ key thật từ compose/.env.
# Lý do: test phải DỪ ĐOÁN — luôn chạy nhánh fallback, không bao giờ gọi
# Gemini/Qdrant thật (chậm, tốn quota, fail khi qdrant không bật).
# Nhánh "có key" được test riêng bằng monkeypatch (xem test_ai_fallback).
os.environ["LLM_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_shop.core.database import Base, get_db
from ai_shop.main import create_app
from ai_shop.api import public_ai


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path}/test.db",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    app = create_app(app_engine=engine)

    # audit log của test ghi vào file tạm
    monkeypatch.setattr("ai_shop.api.orders.AUDIT_FILE", tmp_path / "orders.log")

    # PROMPT CACHE + RATE LIMIT phải vô hiệu trong test:
    # - Redis thật đang chạy → answer cache chờm test này sang test khác (stale!)
    # - rate limit đếm dồn theo IP "testclient" → vượt 15 req → 429 oan uổng
    # LƯU Ý monkeypatch: agent_service import hàm cache THEO TÊN lúc import
    # → phải patch đúng namespace nó dùng, không chỉ patch module cache.
    monkeypatch.setattr("ai_shop.core.cache.get_json", lambda key: None)
    monkeypatch.setattr("ai_shop.core.cache.set_json", lambda key, value, ttl_seconds=300: None)
    monkeypatch.setattr("ai_shop.services.agent_service.cache_get_json", lambda key: None)
    monkeypatch.setattr("ai_shop.services.agent_service.cache_set_json", lambda key, value, ttl_seconds=300: None)
    public_ai._request_log.clear()
    public_ai._sessions.clear()

    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:   # `with` → lifespan chạy: seed 4 danh mục mặc định
        yield c

    app.dependency_overrides.clear()
    engine.dispose()


def register_and_login(client, email="an@example.com", password="password123") -> dict:
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def auth_headers(client):
    return register_and_login(client)


@pytest.fixture
def auth_headers_2(client):
    return register_and_login(client, "binh@example.com")


@pytest.fixture
def seeded_products(client, auth_headers):
    """Chen sẵn sản phẩm trải các danh mục — có 1 món tồn kho thấp để test low-stock."""
    headers = auth_headers
    data = [
        {"name": "Tai nghe Bluetooth", "price": 500000, "stock": 50, "category": "Điện tử"},
        {"name": "Chuột gaming", "price": 800000, "stock": 30, "category": "Điện tử"},
        {"name": "Nồi chiên không dầu", "price": 2500000, "stock": 10, "category": "Gia dụng"},
        {"name": "Áo thun cotton", "price": 150000, "stock": 3, "category": "Thời trang"},  # low stock
    ]
    created = []
    for item in data:
        res = client.post("/products", json=item, headers=headers)
        assert res.status_code == 201, res.text
        created.append(res.json())
    return created


@pytest.fixture
def seeded_orders(client, auth_headers, seeded_products):
    """Chen 2 đơn hàng tháng hiện tại → doanh thu + top_products có số liệu.
    Giá tiền server tự tính từ DB — test chỉ gửi product_id + quantity."""
    headers = auth_headers
    p = {item["name"]: item["id"] for item in seeded_products}
    order1 = client.post("/orders", headers=headers, json={
        "items": [{"product_id": p["Tai nghe Bluetooth"], "quantity": 3},
                  {"product_id": p["Nồi chiên không dầu"], "quantity": 1}]
    })
    order2 = client.post("/orders", headers=headers, json={
        "items": [{"product_id": p["Tai nghe Bluetooth"], "quantity": 2}]
    })
    assert order1.status_code == 201, order1.text
    assert order2.status_code == 201, order2.text
    return [order1.json(), order2.json()]
