"""Cấu hình tập trung (Level 4+): đọc env var một chỗ duy nhất.

pydantic-settings: mỗi field tự map với env var CÙNG TÊN (không phân biệt
hoa/thường) — jwt_secret đọc từ JWT_SECRET, llm_api_key từ LLM_API_KEY...
Nhờ vậy .env + docker-compose chỉ là "nguồn giá trị", code không cần biết
mình đang chạy trong container hay trên máy thật.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ---- Database (Level 4) ----
    # Mặc định sqlite cho chạy nhanh không cần MySQL; docker-compose sẽ đè
    # bằng MySQL qua env DATABASE_URL.
    database_url: str = "sqlite:///./data/expenses.db"

    # ---- JWT (Level 5) ----
    jwt_secret: str = "dev-secret-hay-doi-bang-.env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # token sống 1 ngày

    # ---- LLM (Level 6) ----
    # llm_api_key để trống = chế độ FALLBACK: tính toán cục bộ, app vẫn chạy.
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"  # đổi được: OpenRouter/Gemini...
    llm_model: str = "gpt-4o-mini"

    # ---- CORS (Level 5, bài 42): domain frontend nào được gọi API ----
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    # env_file: khi chạy THẬT ngoài container (cwd = expense-tracker/) sẽ đọc
    # ../.env qua biến môi trường do compose bơm — nên dòng này chỉ là dự phòng.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
