"""Lắp ráp app — như expense-tracker: CORS + exception handlers + lifespan + routers."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

# Cấu hình logging toàn app: không có dòng này, mọi logger.debug(...) đều bị
# nuốt im (Python mặc định chỉ hiển thị WARNING trở lên). Log in ra TERMINAL
# nơi chạy server — Postman/browser không bao giờ thấy log.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from .api import ai, auth, documents, orders, products, public_ai, stats
from .core.config import settings
from .core.database import Base, engine
from .exceptions import AppError, AuthError, ExternalServiceError, LLMError, NotFoundError, PermissionDenied, ValidationError
from .models import Category
from .repositories import CategoryRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Khởi động: tạo bảng (dev; production dùng `alembic upgrade head` — tuần 3)
    + seed danh mục mặc định."""
    Base.metadata.create_all(bind=app.state.engine)
    db = sessionmaker(bind=app.state.engine, expire_on_commit=False)()
    try:
        CategoryRepository(db).seed_defaults()
    finally:
        db.close()
    yield


def _error_handler(status_code: int):
    def handler(request, exc: AppError):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})
    return handler


def create_app(app_engine: Engine | None = None) -> FastAPI:
    app = FastAPI(
        title="AI Shop API",
        description=(
            "E-commerce Backend + AI Business Assistant (project tổng hợp 8 tuần).\n\n"
            "- Backend: Products / Orders (transaction trừ kho) / Stats (Redis cache)\n"
            "- AI: Agent tool-calling, RAG tài liệu (Qdrant), Streaming SSE\n"
            "- Không có LLM_API_KEY → mọi tính năng AI vẫn chạy ở chế độ fallback"
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.engine = app_engine or engine

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(ValidationError, _error_handler(400))
    app.add_exception_handler(NotFoundError, _error_handler(404))
    app.add_exception_handler(AuthError, _error_handler(401))
    app.add_exception_handler(PermissionDenied, _error_handler(403))
    app.add_exception_handler(LLMError, _error_handler(503))
    app.add_exception_handler(ExternalServiceError, _error_handler(503))
    app.add_exception_handler(IntegrityError, _error_handler(400))

    app.include_router(auth.router)
    app.include_router(products.router)
    app.include_router(orders.router)
    app.include_router(stats.router)
    app.include_router(documents.router)
    app.include_router(ai.router)
    app.include_router(public_ai.router)   # bot công khai — không JWT, có rate limit

    # ---- Giao diện chat: mở http://localhost:8000/ là ra bot ----
    static_dir = Path(__file__).resolve().parent / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/", include_in_schema=False)
    def chat_page():
        # trước đây "/" trả 404 — giờ là trang chatbot
        return RedirectResponse("/static/chat.html")

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok", "service": "ai-shop", "version": app.version}

    return app


app = create_app()
