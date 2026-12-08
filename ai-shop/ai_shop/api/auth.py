"""Endpoints xác thực — register / login / me (đã review ở expense-tracker)."""
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import Token, UserCreate, UserOut
from ..services import AuthService
from .deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserOut, summary="Đăng ký")
def register(payload: UserCreate, db: Session = Depends(get_db)):
    return AuthService(db).register(payload.email, payload.password)


@router.post("/login", response_model=Token, summary="Đăng nhập → JWT")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = AuthService(db).authenticate(form.username, form.password)
    return Token(access_token=AuthService.token_for(user))


@router.get("/me", response_model=UserOut, summary="Thông tin tôi (cần token)")
def me(user: User = Depends(get_current_user)):
    return user
