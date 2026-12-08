"""Schemas phần AI (Level 6)."""
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """VD: {"question": "Tháng này tôi tiêu nhiều tiền nhất vào đâu?"}"""

    question: str = Field(min_length=1, max_length=1000)
    month: str | None = Field(default=None, description='"YYYY-MM" — giới hạn 1 tháng')


class AskResponse(BaseModel):
    answer: str          # LLM (hoặc fallback) diễn giải
    analysis: dict       # SỐ LIỆU THẬT từ database — nguồn của sự thật
    source: str          # "llm" hoặc "fallback" (chưa cấu hình key)


class SearchRequest(BaseModel):
    """Tìm kiếm ngữ nghĩa trong ghi chú các khoản chi."""

    query: str = Field(min_length=1, max_length=200, examples=["cà phê với bạn bè"])
    limit: int = Field(default=5, ge=1, le=20)


class SearchItem(BaseModel):
    id: int
    amount: float
    category: str
    note: str
    date: str
    score: float         # 1.0 = giống hệt; embedding càng cao càng liên quan


class SearchResponse(BaseModel):
    query: str
    mode: str            # "semantic" (embeddings) hoặc "keyword" (fallback)
    items: list[SearchItem]


class ForecastResponse(BaseModel):
    """Dự đoán chi tiêu tháng tới (bài 48) — từ trung bình các tháng gần nhất."""

    next_month: str
    based_on_months: list[str]
    total_estimate: float
    by_category: dict[str, float]
