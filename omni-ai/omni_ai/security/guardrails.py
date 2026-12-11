"""GUARDRAILS — port từ ai-shop (chi tiết thiết kế xem docstring bản gốc ở đó).

Vai trò trong OmniAI: MỌI nội dung ngoài (web content, tài liệu upload, câu hỏi
user) đều là DỮ LIỆU KHÔNG ĐÁNG TIN — yêu cầu cứng mục 6 của Dự-án-OmniAI.md.
Các stage sau (web_research/rag) sẽ gọi wrap_untrusted() khi nhét nội dung vào prompt.
"""
import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

MAX_INPUT_LENGTH = 4000

_INJECTION_PATTERNS = [
    r"b[o0] qua (tat ca )?(huong dan|luat|chi dan)",
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (your |all )?instructions",
    r"(tiet lo|cho toi|xem|reveal|show).{0,20}(system prompt|lenh he thong|huong dan he thong)",
    r"(gio|nay|bay gio) may la",
    r"gia vo nhu (ban )?la",
]

_RE_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f​‌‍‪-‮]")
_RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_RE_PHONE_VN = re.compile(r"(?<!\d)(?:\+84|84|0)(?:3|5|7|8|9)\d{8}(?!\d)")
_SYSTEM_PROMPT_LEAK_MARKERS = ["QUY TẮC BẮT BUỘC", "hướng dẫn hệ thống của bạn là"]


def _ascii_lower(text: str) -> str:
    no_marks = "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )
    return no_marks.replace("đ", "d").replace("Đ", "D").lower()


def sanitize(text: str, max_length: int = MAX_INPUT_LENGTH) -> str:
    return _RE_CONTROL.sub("", text or "").strip()[:max_length]


def detect_injection(text: str) -> bool:
    q = _ascii_lower(text or "")
    return any(re.search(p, q) for p in _INJECTION_PATTERNS)


def guard_user_question(text: str) -> str:
    from ..core.exceptions import ValidationError

    cleaned = sanitize(text)
    if detect_injection(cleaned):
        logger.warning("[Guardrail] chặn input nghi prompt-injection: %r", cleaned[:120])
        raise ValidationError("Câu hỏi chứa mẫu lệnh bị chặn bởi guardrail an toàn.")
    return cleaned


def wrap_untrusted(text: str, tag: str = "untrusted") -> str:
    """Bọc nội dung ngoài (web/tài liệu) trong thẻ delimiter — chống indirect injection."""
    return f"<{tag}>{text}</{tag}>"


def filter_output(answer: str) -> str:
    if not answer:
        return answer
    redacted = _RE_EMAIL.sub("[email-đã-che]", answer)
    redacted = _RE_PHONE_VN.sub("[sđt-đã-che]", redacted)
    for marker in _SYSTEM_PROMPT_LEAK_MARKERS:
        if marker in redacted:
            logger.warning("[Guardrail] answer lộ system prompt → che toàn bộ")
            return "[Nội dung bị chặn bởi guardrail: câu trả lời vô tình tiết lộ hướng dẫn nội bộ.]"
    return redacted
