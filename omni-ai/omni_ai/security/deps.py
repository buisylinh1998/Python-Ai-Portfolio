"""Dependencies bảo mật — Authentication (JWT) + Authorization (RBAC).

RBAC: role trên User ("admin"/"customer") — endpoint khai báo
Depends(get_current_admin) là chỉ admin đi qua. Mở rộng sau: permission
granular theo tool/feature (đọc từ bảng permissions).
"""
import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..auth.models import User
from ..core.database import get_db
from ..core.exceptions import AuthError, PermissionDenied
from ..core.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    try:
        user_id = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise AuthError("Token không hợp lệ hoặc đã hết hạn")

    user = db.get(User, user_id)
    if user is None:
        raise AuthError("Tài khoản không tồn tại")
    return user


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise PermissionDenied(f"Hành động này chỉ dành cho admin (bạn là {user.role})")
    return user
