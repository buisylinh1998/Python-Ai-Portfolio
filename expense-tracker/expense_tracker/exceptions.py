"""Lỗi nghiệp vụ của app — mỗi lớp map thẳng tới 1 HTTP status (dịch ở main.py).

Vì sao vẫn giữ kiểu này khi có FastAPI? Vì service/repository phải "ngôn ngữ
được độc lập": raise ValidationError thì cả api.py lẫn script/test nào gọi
service đều hiểu, không phụ thuộc HTTP.
"""


class AppError(Exception):
    """Cha của mọi lỗi nghiệp vụ."""


class ValidationError(AppError):
    """Dữ liệu không hợp lệ → HTTP 400."""


class NotFoundError(AppError):
    """Không tìm thấy bản ghi → HTTP 404."""


class AuthError(AppError):
    """Chưa đăng nhập / sai thông tin / token hỏng → HTTP 401."""


class LLMError(AppError):
    """Gọi nhà cung cấp AI thất bại / chưa cấu hình → HTTP 503."""
