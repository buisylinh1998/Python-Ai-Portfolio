"""Cấu hình tập trung — env var ↔ field tự map theo tên (pydantic-settings).

Mới so với expense-tracker: REDIS_URL (cache) + QDRANT_URL (vector DB).
Quy tắc giống nhau: giá trị KHÔNG bí mật nằm ở docker-compose.environment,
bí mật (JWT_SECRET, LLM_API_KEY) nằm ở .env — code không quan tâm nguồn.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ---- Database (MySQL qua compose; sqlite là fallback chạy nhanh/test) ----
    database_url: str = "sqlite:///./data/ai_shop.db"

    # ---- Redis cache (tuần 3) ----
    redis_url: str = "redis://localhost:6379/0"

    # ---- Qdrant vector DB (tuần 6 — RAG) ----
    qdrant_url: str = "http://localhost:6333"

    # ---- JWT ----
    jwt_secret: str = "dev-secret-hay-doi-bang-.env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    # ---- LLM (tuần 5-7) — key để trống = mọi tính năng AI chạy FALLBACK cục bộ ----
    # QUY TẮC BẢO MẬT: key KHÔNG BAO GIỜ nằm trong file code này (code sẽ lên git).
    # Key thật điền ở file .env (đã gitignore) — giá trị dưới đây chỉ là default trung tính.
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_embed_model: str = "text-embedding-3-small"

    # ---- COST TRACKING (checklist bổ sung): giá USD / 1 triệu token ----
    # Điền theo bảng giá provider đang dùng để debug.cost_usd gần đúng.
    # Mặc định dưới đây ≈ Gemini flash-lite tier.
    llm_cost_input_per_1m: float = 0.10
    llm_cost_output_per_1m: float = 0.40

    # ---- CORS ----
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
