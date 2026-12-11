"""Kết nối PostgreSQL (pattern ai-shop: engine + session + get_db + Base).

Alembic là nguồn sự thật của schema trong production (G1 đã setup);
lifespan vẫn create_all để dev khởi động nhanh không cần chạy migration.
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
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Class cha mọi model — metadata dùng chung cho Alembic."""


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
