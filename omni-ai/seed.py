"""Seed — nạp user admin demo (schema do Alembic quản; file này CHỈ seed dữ liệu).

Chạy sau khi alembic upgrade head (trong container):
    python seed.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from omni_ai.auth.models import User
from omni_ai.core.database import Base, SessionLocal, engine
from omni_ai.core.security import hash_password

DEMO_EMAIL = "admin@example.com"
DEMO_PASSWORD = "password123"


def seed() -> None:
    Base.metadata.create_all(engine)   # bảng còn thiếu (dev); schema thật = alembic

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == DEMO_EMAIL).first():
            print(f"✓ User demo đã tồn tại: {DEMO_EMAIL} / {DEMO_PASSWORD}")
            return
        user = User(email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD), role="admin")
        db.add(user)
        db.commit()
        print(f"✓ Tạo user demo (admin): {DEMO_EMAIL} / {DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
