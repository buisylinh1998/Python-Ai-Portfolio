"""Bảo mật (Level 5): hash mật khẩu (bài 36) + JWT (bài 39).

- bcrypt: hash MỘT CHIỀU có salt — lưu password_hash trong DB, không bao giờ
  lưu mật khẩu thô. Kiểm tra = hash lại rồi so, không "giải mã".
- JWT: chuỗi ký tên (signed) chứa {sub: user_id, exp: hạn}. Client gửi kèm
  header Authorization: Bearer <token> — server chỉ cần verify chữ ký, KHÔNG
  cần lưu session ở đâu cả (stateless ≈ JWT middleware của Go).
"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .config import settings


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode())
    except ValueError:
        return False  # hash trong DB bị hỏng dạng — coi như sai mật khẩu


def create_access_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),  # "subject" = ai đang nói chuyện (JWT yêu cầu string)
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int:
    """Trả về user_id. Token sai/hết hạn → jwt.InvalidTokenError (bên gọi tự bắt)."""
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    return int(payload["sub"])
