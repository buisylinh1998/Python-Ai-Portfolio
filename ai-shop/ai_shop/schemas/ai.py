"""Schemas phần AI — Agent (tuần 7), Streaming (tuần 5), RAG docs (tuần 6)."""
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Câu hỏi kinh doanh cho Agent. VD: "Sản phẩm nào bán chạy nhất?\""""

    question: str = Field(min_length=1, max_length=1000)


class ToolTrace(BaseModel):
    """Dấu vết agent đã làm gì — frontend hiển thị 'đang tra...' cho minh bạch."""

    tool: str
    args: dict


class AgentAnswer(BaseModel):
    answer: str                     # LLM diễn giải (hoặc fallback dựng từ số liệu)
    tool_trace: list[ToolTrace]     # agent đã chạy những tool nào, với tham số gì
    sources: list[dict]             # nguồn dữ liệu: {type: "mysql"/"qdrant", ref: ...}
    # Field debug tuỳ chọn — response_model LỌC field: field nào không khai báo
    # ở đây sẽ bị FastAPI bỏ khỏi JSON kể cả service có trả về (giống UserOut
    # không có password_hash). Muốn Postman thấy debug → phải khai báo ở đây.
    debug: dict | None = None


class ChatRequest(BaseModel):
    """Streaming chat — endpoint /ai/chat/stream."""

    message: str = Field(min_length=1, max_length=2000)


class DocSearchItem(BaseModel):
    """1 mảnh tài liệu tìm được (RAG) — kèm title để trích NGUỒN citation."""

    title: str
    text: str
    score: float


class DocSearchResponse(BaseModel):
    query: str
    mode: str                       # "semantic (qdrant)" hoặc "keyword (fallback)"
    items: list[DocSearchItem]
