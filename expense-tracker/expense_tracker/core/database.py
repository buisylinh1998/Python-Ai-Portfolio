"""Kết nối database (Level 4, bài 28): engine + session + Base.

So sánh với Go cho dễ hình dung:
    engine      ≈ *sql.DB   (connection pool, tạo 1 lần)
    Session     ≈ *gorm.DB / transaction context (1 phiên làm việc)
    get_db      ≈ middleware cấp connection cho mỗi request rồi tự đóng

Base: class cha mà mọi model kế thừa — SQLAlchemy dùng nó để biết bảng nào
cần create khi gọi Base.metadata.create_all(engine).
"""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

# SQLite tự tạo FILE nhưng không tự tạo THƯ MỤC CHA → tự chuẩn bị sẵn,
# nếu không sẽ gặp "unable to open database file" khi thư mục chưa có.
if settings.database_url.startswith("sqlite") and ":memory:" not in settings.database_url:
    _sqlite_file = Path(settings.database_url.replace("sqlite:///", "", 1))
    if str(_sqlite_file.parent) not in ("", "."):
        _sqlite_file.parent.mkdir(parents=True, exist_ok=True)

# SQLite (chỉ dùng khi dev nhanh/test) cần cờ này vì FastAPI chạy endpoint
# "def" trong thread pool — nhiều thread dùng chung 1 connection.
_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=_connect_args, pool_pre_ping=True)

# expire_on_commit=False: sau commit vẫn đọc được thuộc tính của object
# (không bị SQLAlchemy "detached" khi FastAPI serialize response).
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Class cha cho mọi model — metadata gốc để create_all()."""


def get_db():
    """Dependency FastAPI: mỗi request nhận 1 session, xong tự đóng."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
