"""Lắp ráp app FastAPI — OmniAI (pattern ai_shop.main, đặc biệt: BẮT BUỘC exception
handlers đầy đủ + lifespan create_all chỉ là dev-convenience, production = alembic)."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import engine_from_config  # noqa: F401 (alembic env dùng riêng)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from .auth.models import User  # noqa: F401 — nạp model vào Base.metadata
from .auth.router import router as auth_router
from .chat.models import Conversation, Message  # noqa: F401 — metadata cho Alembic
from .chat.router import router as chat_router
from .data_analysis.models import Dataset  # noqa: F401 — metadata cho Alembic
from .data_analysis.router import router as data_router
from .memory.models import UserFact, UserPreference  # noqa: F401 — metadata
from .memory.router import router as memory_router
from .rag.models import Document, DocumentChunk  # noqa: F401 — metadata cho Alembic
from .rag.router import router as rag_router
from .tools.router import router as tools_router
from .web_research.router import router as research_router
from .agent.router import router as agent_router
from .core.config import settings
from .core.database import Base, engine
from .core.exceptions import (
    AppError,
    AuthError,
    ExternalServiceError,
    LLMError,
    NotFoundError,
    PermissionDenied,
    ToolExecutionError,
    ValidationError,
)
from .security.deps import get_db  # noqa: F401

VERSION = "0.8.0"  # G1–G8 hoàn thành (G9 security/evals + G10 frontend còn tiếp)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # DEV convenience: create_all; PRODUCTION: `alembic upgrade head` (CI/CD chạy)
    Base.metadata.create_all(bind=app.state.engine)
    yield


def _error_handler(status_code: int):
    def handler(request, exc: AppError) -> JSONResponse:
        logger.warning("[HTTP %s] %s: %s", status_code, type(exc).__name__, exc)
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})
    return handler


def create_app(app_engine: Engine | None = None) -> FastAPI:
    app = FastAPI(
        title="OmniAI API",
        description="Nền tảng Trợ lý AI đa năng + AI Agent — G1–G8: auth/RBAC · chat đa provider · tools/approval · web research · RAG · data analysis · agent LangGraph · memory",
        version=VERSION,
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
    app.add_exception_handler(ToolExecutionError, _error_handler(500))
    app.add_exception_handler(IntegrityError, _error_handler(400))

    app.include_router(auth_router)
    app.include_router(chat_router)      # G2 — chat engine + SSE streaming
    app.include_router(tools_router)     # G3 — tool registry/executor/approvals
    app.include_router(research_router)  # G4 — web research
    app.include_router(rag_router)       # G5 — RAG + documents
    app.include_router(data_router)      # G6 — data analysis
    app.include_router(agent_router)     # G7 — AI Agent LangGraph
    app.include_router(memory_router)    # G8 — memory preferences/facts

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok", "service": "omni-ai", "version": VERSION}

    return app


app = create_app()
