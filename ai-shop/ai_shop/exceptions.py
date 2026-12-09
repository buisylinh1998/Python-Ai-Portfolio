"""Lỗi nghiệp vụ — mỗi lớp map 1 HTTP status (dịch ở main.py, như expense-tracker).

Thêm mới so với expense-tracker:
    ExternalServiceError — Redis/Qdrant/LLM gặp sự cố (→ 503)
    Ý tưởng: hạ tầng ngoài chết thì client phải biết rõ "lỗi AI/cache",
    không phải lỗi 500 chung chung khó debug.
"""


class AppError(Exception):
    """Cha của mọi lỗi nghiệp vụ."""


class ValidationError(AppError):
    """Dữ liệu không hợp lệ → HTTP 400."""


class NotFoundError(AppError):
    """Không tìm thấy bản ghi → HTTP 404."""


class AuthError(AppError):
    """Chưa đăng nhập / sai thông tin / token hỏng → HTTP 401."""


class PermissionDenied(AppError):
    """Đã đăng nhập nhưng không đủ vai trò (vd customer gọi endpoint admin) → HTTP 403.

    Phân biệt chuẩn HTTP: 401 = "mày là ai?" (chưa xác thực),
    403 = "ta biết mày là ai rồi, nhưng mày không được phép" (phân quyền)."""


class LLMError(AppError):
    """Gọi nhà cung cấp AI thất bại / chưa cấu hình → HTTP 503."""


class ExternalServiceError(AppError):
    """Redis / Qdrant lỗi → HTTP 503.

    Lưu ý thiết kế: CACHE chết thì KHÔNG raise — cache chỉ là tăng tốc,
    chết cache API vẫn chạy (core/cache.py nuốt lỗi). Chỉ raise khi lỗi
    xảy ra ở đường dính bắt buộc (vd RAG cần Qdrant mà không có fallback).
    """
