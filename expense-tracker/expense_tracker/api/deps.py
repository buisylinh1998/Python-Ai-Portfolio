"""Dependencies dùng chung (Level 5, bài 40 — "middleware/dependencies").

FastAPI không có middleware kiểu Gin; thay vào đó là Depends(): hàm được gọi
trước endpoint, kết quả được tiêm vào tham số. get_current_user = "gác cổng":
    header Authorization: Bearer <token> → decode JWT → object User
Endpoint nào khai báo `user = Depends(get_current_user)` là tự được bảo vệ.
"""
import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import decode_access_token
from ..exceptions import AuthError
from ..models import User

# tokenUrl chỉ là THÔNG TIN cho Swagger (nút "Authorize" biết POST /auth/login)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    try:
        user_id = decode_access_token(token)
    except jwt.InvalidTokenError:  # bao gồm cả hết hạn (ExpiredSignatureError)
        raise AuthError("Token không hợp lệ hoặc đã hết hạn")

    user = db.get(User, user_id)
    if user is None:
        raise AuthError("Tài khoản không tồn tại")
    return user
