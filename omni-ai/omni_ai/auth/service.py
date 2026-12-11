"""Nghiệp vụ đăng ký/đăng nhập + bootstrap admin (user đầu tiên = admin)."""
from ..core.security import create_access_token, hash_password, verify_password
from ..core.exceptions import AuthError, ValidationError
from .models import ROLES, User
from .repo import UserRepository


class AuthService:
    def __init__(self, db) -> None:
        self.users = UserRepository(db)

    def register(self, email: str, password: str) -> User:
        if len(password) < 8:
            raise ValidationError("Mật khẩu tối thiểu 8 ký tự")
        if self.users.get_by_email(email) is not None:
            raise ValidationError("Email này đã được đăng ký")
        role = "admin" if self.users.count() == 0 else "customer"   # bootstrap admin
        return self.users.create(email, hash_password(password), role=role)

    def authenticate(self, email: str, password: str) -> User:
        user = self.users.get_by_email(email)
        # thông báo chung chung — chống user enumeration (dò email nào đã đăng ký)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthError("Email hoặc mật khẩu không đúng")
        return user

    @staticmethod
    def token_for(user: User) -> str:
        return create_access_token(user.id)


def assert_valid_role(role: str) -> str:
    if role not in ROLES:
        raise ValidationError(f"Role '{role}' không hợp lệ. Nhận một trong: {', '.join(ROLES)}")
    return role
