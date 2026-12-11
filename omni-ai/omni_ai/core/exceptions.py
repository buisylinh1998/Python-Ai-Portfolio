"""Lỗi nghiệp vụ — mỗi lớp map 1 HTTP status (dịch ở main.py)."""


class AppError(Exception):
    """Cha của mọi lỗi nghiệp vụ."""


class ValidationError(AppError):
    """Dữ liệu không hợp lệ → 400."""


class NotFoundError(AppError):
    """Không tìm thấy → 404."""


class AuthError(AppError):
    """Chưa xác thực / sai thông tin / token hỏng → 401."""


class PermissionDenied(AppError):
    """Đã xác thực nhưng thiếu vai trò → 403 (RBAC)."""


class LLMError(AppError):
    """Provider LLM lỗi / chưa cấu hình → 503."""


class ExternalServiceError(AppError):
    """Dịch vụ ngoài (Qdrant/Redis/Tavily/Crawler) lỗi → 503."""


class ToolExecutionError(AppError):
    """Tool chạy thất bại sau retry → 500."""
