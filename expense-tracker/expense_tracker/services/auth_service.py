"""Nghiệp vụ đăng ký/đăng nhập (Level 5, bài 36-39).

Service kiểm tra "luật chơi" (email đã tồn tại? mật khẩu đủ dài? mật khẩu
đúng?) rồi nhờ repository chạm DB. Lỗi toàn raise AppError — api.py dịch
thành HTTP status.
"""
from ..core.security import create_access_token, hash_password, verify_password
from ..exceptions import AuthError, ValidationError
from ..models import User
from ..repositories import UserRepository


class AuthService:
    def __init__(self, db) -> None:
        self.users = UserRepository(db)

    def register(self, email: str, password: str) -> User:
        if len(password) < 8:
            raise ValidationError("Mật khẩu tối thiểu 8 ký tự")
        if self.users.get_by_email(email) is not None:
            raise ValidationError("Email này đã được đăng ký")
        return self.users.create(email, hash_password(password))

    def authenticate(self, email: str, password: str) -> User:
        user = self.users.get_by_email(email)
        # Thông báo chung chung cho cả "không có email" và "sai mật khẩu"
        # → không cho kẻ xấu dò xem email nào đã đăng ký (user enumeration).
        if user is None or not verify_password(password, user.password_hash):
            raise AuthError("Email hoặc mật khẩu không đúng")
        return user

    @staticmethod
    def token_for(user: User) -> str:
        return create_access_token(user.id)
