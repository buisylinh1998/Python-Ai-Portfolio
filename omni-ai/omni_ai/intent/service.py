"""INTENT DETECTION (G3) — phân loại ý định người dùng để route.

Thiết kế 2 tầng (đúng chuẩn production):
    TẦNG 1 (file này): rule-based, DỪ ĐOÁN, offline — dùng làm fast-path
    và làm ground-truth cho evals. So theo ranh giới từ trên text bỏ dấu.
    TẦNG 2 (G7): LLM classification cho câu mơ hồ — rule không khớp thì
    default 'general_qa', agent tự quyết định.

Intent không khớp gì → "general_qa" (chat thường), KHÔNG bao giờ trả rỗng.
"""
import re
import unicodedata
from dataclasses import dataclass

from ..core.exceptions import ValidationError


@dataclass(frozen=True)
class Intent:
    name: str
    description: str
    keywords: tuple[str, ...]   # từ khoá đã bỏ dấu; có khoảng trắng = so cụm


INTENTS = (
    Intent("data_analysis", "Phân tích dữ liệu (CSV/Excel, thống kê, biểu đồ)",
           ("phan tich du lieu", "bieu do", "thong ke", "csv", "excel", "du lieu")),
    Intent("web_research", "Tìm kiếm Internet, tin tức mới",
           ("tim tren mang", "tim kiem internet", "tin tuc", "moi nhat ve", "search web", "thi truong hien nay")),
    Intent("document_qa", "Hỏi đáp trên tài liệu đã upload (RAG)",
           ("tai lieu", "pdf", "docx", "van ban da tai", "noi dung tep")),
    Intent("coding", "Viết/giải thích code",
           ("viet code", "python", "ham", "loi code", "debug", "script")),
    Intent("automation", "Tự động hoá thao tác (gọi API, đặt lịch, ghi dữ liệu)",
           ("tu dong", "dat lich", "goi api", "webhook", "dong bo")),
)


def _deaccent(text: str) -> str:
    no_marks = "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )
    return no_marks.replace("đ", "d").replace("Đ", "D").lower()


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", _deaccent(text)))


def detect_intent(question: str) -> str:
    """Trả tên intent. So: cụm từ khoá có trong câu, HOẶC từ đơn nằm trong tập từ."""
    q = _deaccent(question)
    words = _words(question)
    best_name, best_hits = "general_qa", 0
    for intent in INTENTS:
        hits = 0
        for key in intent.keywords:
            if " " in key:
                hits += 2 if key in q else 0
            elif key in words:
                hits += 1
        if hits > best_hits:
            best_name, best_hits = intent.name, hits
    return best_name


def assert_supported(intent: str) -> str:
    known = {i.name for i in INTENTS} | {"general_qa"}
    if intent not in known:
        raise ValidationError(f"Intent '{intent}' không nằm trong danh sách hỗ trợ: {', '.join(sorted(known))}")
    return intent
