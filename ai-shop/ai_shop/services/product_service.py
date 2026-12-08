"""Nghiệp vụ sản phẩm — CRUD + chi tiết CÓ CACHE REDIS (tuần 3).

FLOW GET /products/{id} (cache-aside trọn vẹn):
    1. cache.get_json(f"shop:product:{id}")
       ├─ HIT  → dict có sẵn → trả ngay (0 query MySQL)
       └─ MISS → repo.get → không thấy → 404
                → thấy → to_dict() → cache.set_json(ttl 5 phút) → trả
FLOW GHI (điều kiện không ra stale):
    update/delete → cache.delete_prefix("shop:product:") + xoá luôn detail key
NGUYÊN TẮC: dict trả ra cache phải là JSON thuần (không object ORM) —
nên có to_dict() biến Product → dict trước khi set cache.
"""
from __future__ import annotations  # annotation lười — tránh trap method list che builtin

from ..core import cache
from ..exceptions import NotFoundError, ValidationError
from ..models import Product
from ..repositories import CategoryRepository, ProductRepository


class ProductService:
    def __init__(self, db) -> None:
        self.products = ProductRepository(db)
        self.categories = CategoryRepository(db)

    # ---------- helpers ----------

    def _require_category_id(self, category_name: str) -> int:
        category = self.categories.get_by_name(category_name)
        if category is None:
            listed = ", ".join(c.name for c in self.categories.list())
            raise ValidationError(f"Danh mục '{category_name}' không tồn tại. Danh mục hiện có: {listed}")
        return category.id

    def _require_product(self, product_id: int) -> Product:
        product = self.products.get(product_id)
        if product is None:
            raise NotFoundError(f"Không có sản phẩm nào với id={product_id}")
        return product

    @staticmethod
    def _to_dict(product: Product) -> dict:
        """Product (ORM) → dict thuần JSON — dạng này mới lưu được Redis."""
        return {
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "price": product.price,
            "stock": product.stock,
            "category": product.category,
        }

    # ---------- đọc: có cache ----------

    def detail(self, product_id: int) -> dict:
        key = f"shop:product:{product_id}"
        cached = cache.get_json(key)
        if cached is not None:
            cached["_cache"] = "hit"       # cờ để Postman/browser thấy cache đang chạy
            return cached

        product = self._require_product(product_id)
        data = self._to_dict(product)
        data["_cache"] = "miss"
        cache.set_json(key, data, ttl_seconds=300)
        return data

    def list(self, **filters) -> tuple[list[Product], int]:
        # resolve TÊN danh mục → ID trước khi xuống repo (repo chỉ filter bằng khóa ngoại).
        # Danh mục không tồn tại → id không bao giờ có → kết quả rỗng (hành vi REST hợp lý).
        category_name = filters.pop("category", None)
        if category_name is not None:
            category = self.categories.get_by_name(category_name)
            filters["category_id"] = category.id if category else -1
        return self.products.list(**filters)

    # ---------- ghi: luôn invalidate cache ----------

    def create(self, data) -> Product:
        category_id = self._require_category_id(data.category)
        product = self.products.create(
            category_id,
            name=data.name.strip(),
            description=data.description.strip(),
            price=data.price,
            stock=data.stock,
        )
        cache.delete_prefix("shop:product:")   # tạo sản phẩm mới không ảnh hưởng key cũ,
        return product                          # xoá cho chắc — an toàn > tối ưu

    def update(self, product_id: int, changes: dict) -> Product:
        product = self._require_product(product_id)
        if "category" in changes and changes["category"] is not None:
            changes["category_id"] = self._require_category_id(changes.pop("category"))
        for field, value in changes.items():
            if value is not None:
                setattr(product, field, value)
        saved = self.products.save(product)
        # QUAN TRỌNG: xoá cache của sản phẩm vừa đổi — bỏ dòng này = trả dữ liệu cũ!
        cache.delete_prefix("shop:product:")
        return saved

    def delete(self, product_id: int) -> Product:
        product = self._require_product(product_id)
        self.products.delete(product)
        cache.delete_prefix("shop:product:")
        return product

    def low_stock(self, threshold: int) -> list[Product]:
        return self.products.low_stock(threshold)
