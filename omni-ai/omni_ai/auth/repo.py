"""Repository user — mọi query bảng users nằm ở đây."""
from sqlalchemy.orm import Session

from .models import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email.strip().lower()).first()

    def count(self) -> int:
        return self.db.query(User).count()

    def create(self, email: str, password_hash: str, role: str = "customer") -> User:
        user = User(email=email.strip().lower(), password_hash=password_hash, role=role)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
