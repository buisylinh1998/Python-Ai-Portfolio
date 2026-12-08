"""Repository danh mục (Level 4, bài 30): MỌI truy vấn bảng categories nằm ở đây.

Repository = "thư viện câu SELECT/INSERT" — service gọi nó thay vì viết
SQL/ORM trực tiếp. Đổi MySQL → PostgreSQL sau này chỉ sửa tầng này.
"""
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import Category, DEFAULT_CATEGORIES


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Category]:
        return self.db.query(Category).order_by(Category.name).all()

    def get_by_name(self, name: str) -> Category | None:
        # func.lower → "FOOD" và "food" coi là một (So sánh chuỗi trong SQL)
        return (
            self.db.query(Category)
            .filter(func.lower(Category.name) == name.strip().lower())
            .first()
        )

    def create(self, name: str) -> Category:
        category = Category(name=name.strip().lower())
        self.db.add(category)   # "insert này giúp tôi"
        self.db.commit()        # chốt transaction (≈ tx.Commit của Go)
        self.db.refresh(category)  # lấy lại id do DB sinh
        return category

    def seed_defaults(self) -> None:
        """Nạp 4 danh mục mặc định lúc khởi động — idempotent (chạy lại không sao)."""
        for name in DEFAULT_CATEGORIES:
            if self.get_by_name(name) is None:
                self.db.add(Category(name=name))
        self.db.commit()
