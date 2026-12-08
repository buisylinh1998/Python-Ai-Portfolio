"""Kết nối MySQL — giống hệt expense-tracker (engine + session + get_db).

Đọc lại flow: env DATABASE_URL (compose) → Settings → create_engine →
mỗi request nhận 1 session qua Depends(get_db) → repository dùng session
→ commit = transaction chốt.
"""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

if settings.database_url.startswith("sqlite") and ":memory:" not in settings.database_url:
    _sqlite_file = Path(settings.database_url.replace("sqlite:///", "", 1))
    if str(_sqlite_file.parent) not in ("", "."):
        _sqlite_file.parent.mkdir(parents=True, exist_ok=True)

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=_connect_args, pool_pre_ping=True)

# expire_on_commit=False → sau commit vẫn đọc thuộc tính object (serialize response)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Class cha mọi model — Base.metadata = sơ đồ toàn bộ bảng."""


def get_db():
    """Dependency: 1 request = 1 session; request xong tự đóng."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
