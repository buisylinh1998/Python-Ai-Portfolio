"""Cấu hình tập trung — env var ↔ field tự map (pydantic-settings, pattern ai-shop)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ---- Database (PostgreSQL từ G1 — quyết định kiến trúc đã chốt) ----
    database_url: str = "postgresql+psycopg://omni:omni@postgres:5432/omniai"

    # ---- Infra ----
    redis_url: str = "redis://redis:6379/0"
    qdrant_url: str = "http://qdrant:6333"
    vector_dim: int = 768              # chiều vector phải khớp embed model (text-embedding-004=768, openai-3-small=1536)

    # ---- Security (JWT + RBAC) ----
    jwt_secret: str = "dev-secret-hay-doi-bang-.env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    # ---- LLM (G2): đa provider qua LLM_PROVIDER — không phụ thuộc 1 vendor ----
    llm_provider: str = "gemini"   # "gemini" | "openai"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    llm_model: str = "gemini-3.5-flash-lite"
    llm_embed_model: str = "text-embedding-004"

    # ---- Cost tracking (USD / 1M token) ----
    llm_cost_input_per_1m: float = 0.10
    llm_cost_output_per_1m: float = 0.40

    # ---- Observability (G9): Langfuse — key trống = no-op ----
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # ---- Mock/test mode (mục 6 prompt: thiếu key → mock, production tắt) ----
    llm_allow_mock: bool = True

    # ---- Web Research (G4) ----
    tavily_api_key: str = ""

    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
