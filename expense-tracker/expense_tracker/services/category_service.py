"""Nghiệp vụ danh mục (Level 4)."""
from ..exceptions import ValidationError
from ..models import Category
from ..repositories import CategoryRepository


class CategoryService:
    def __init__(self, db) -> None:
        self.categories = CategoryRepository(db)

    def list(self) -> list[Category]:
        return self.categories.list()

    def create(self, name: str) -> Category:
        clean = name.strip().lower()
        if not clean:
            raise ValidationError("Tên danh mục không được để trống")
        if any(ch.isspace() for ch in clean):
            raise ValidationError("Tên danh mục không được chứa khoảng trắng (dùng gạch nối)")
        if self.categories.get_by_name(clean) is not None:
            raise ValidationError(f"Danh mục '{clean}' đã tồn tại")
        return self.categories.create(clean)
