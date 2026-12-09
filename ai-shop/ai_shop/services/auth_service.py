"""Nghiệp vụ đăng ký/đăng nhập — y hệt expense-tracker (đã review kỹ ở đó)."""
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
        # BOOTSTRAP PHÂN QUYỀN: user ĐẦU TIÊN của hệ thống = admin (pattern chuẩn —
        # hệ trống cần ít nhất 1 người có quyền cao nhất). Các user sau = customer.
        role = "admin" if self.users.count() == 0 else "customer"
        return self.users.create(email, hash_password(password), role=role)

    def authenticate(self, email: str, password: str) -> User:
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthError("Email hoặc mật khẩu không đúng")
        return user

    @staticmethod
    def token_for(user: User) -> str:
        return create_access_token(user.id)
