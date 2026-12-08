"""JWT gác cổng — giống expense-tracker (đã review kỹ ở đó)."""
import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import decode_access_token
from ..exceptions import AuthError
from ..models import User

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
