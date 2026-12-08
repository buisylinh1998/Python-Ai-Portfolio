"""Repository danh mục + seed danh mục mặc định lúc khởi động."""
from sqlalchemy.orm import Session

from ..models import Category, DEFAULT_CATEGORIES


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Category]:
        return self.db.query(Category).order_by(Category.name).all()

    def get_by_name(self, name: str) -> Category | None:
        """So sánh tên phía PYTHON (không func.lower trong SQL).

        Lý do: lower() của SQLite chỉ xử lý ASCII → lower('Điện tử') giữ nguyên
        'Đ' hoa → so với 'điện tử' (Python lower) sẽ KHÔNG khớp, dù danh mục tồn tại.
        MySQL lower() xử lý Unicode chuẩn nên không dính — nhưng code phải chạy
        đúng trên cả SQLite (test). Bảng danh mục nhỏ → load về Python so là đủ.
        """
        wanted = name.strip().lower()
        for category in self.db.query(Category).all():
            if category.name.strip().lower() == wanted:
                return category
        return None

    def create(self, name: str) -> Category:
        category = Category(name=name.strip())
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        return category

    def seed_defaults(self) -> None:
        """Nạp danh mục mặc định lúc app khởi động (idempotent)."""
        for name in DEFAULT_CATEGORIES:
            if self.get_by_name(name) is None:
                self.db.add(Category(name=name))
        self.db.commit()
