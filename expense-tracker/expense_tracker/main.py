"""Lắp ráp ứng dụng FastAPI: routers + CORS + exception handlers + lifespan.

Đây là "hàm main()" của bản API — không chứa logic nghiệp vụ nào, chỉ nối
các tầng với nhau. FastAPI instance được tạo qua create_app() (app factory)
để test có thể tạo app với database riêng (sqlite tạm) dễ dàng.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from .api import ai, auth, budget, category, expense
from .core.config import settings
from .core.database import Base, engine
from .exceptions import AppError, AuthError, LLMError, NotFoundError, ValidationError
from .models import Category
from .repositories import CategoryRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Chạy 1 lần lúc app khởi động (≈ OnStartup của Go):
    tạo bảng nếu chưa có + nạp danh mục mặc định."""
    Base.metadata.create_all(bind=app.state.engine)
    db = sessionmaker(bind=app.state.engine, expire_on_commit=False)()
    try:
        CategoryRepository(db).seed_defaults()
    finally:
        db.close()
    yield
    # (điểm dọn dẹp khi tắt app — hiện chưa cần gì)


def _error_handler(status_code: int):
    def handler(request, exc: AppError):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})
    return handler


def create_app(app_engine: Engine | None = None) -> FastAPI:
    app = FastAPI(
        title="Expense Tracker API",
        description=(
            "Project xuyên suốt Python → AI Engineer.\n\n"
            "- **Level 3**: CRUD + thống kê (JWT bảo vệ từ Level 5)\n"
            "- **Level 4**: MySQL + SQLAlchemy + phân trang/lọc/sắp xếp\n"
            "- **Level 5**: register/login JWT, CORS, audit log nền\n"
            "- **Level 6**: AI — hỏi đáp chi tiêu, tìm kiếm ngữ nghĩa, dự đoán"
        ),
        version="0.6.0",
        lifespan=lifespan,
    )
    app.state.engine = app_engine or engine

    # ---- Level 5, bài 42: CORS — domain frontend nào được gọi API ----
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---- Bài 25-26: lỗi nghiệp vụ → HTTP status thống nhất ----
    app.add_exception_handler(ValidationError, _error_handler(400))
    app.add_exception_handler(NotFoundError, _error_handler(404))
    app.add_exception_handler(AuthError, _error_handler(401))
    app.add_exception_handler(LLMError, _error_handler(503))
    app.add_exception_handler(
        IntegrityError,
        _error_handler(400),  # vi phạm UNIQUE/FS (vd email trùng) → lỗi dữ liệu client
    )

    app.include_router(auth.router)
    app.include_router(expense.router)
    app.include_router(category.router)
    app.include_router(budget.router)
    app.include_router(ai.router)

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok", "service": "expense-tracker", "version": app.version}

    return app


app = create_app()
