"""Repository sản phẩm — CRUD + lọc + tìm kiếm + tồn kho thấp.

Giống ExpenseRepository: mọi query qua class này, api/service không viết SQL tay.
"""
from __future__ import annotations  # annotation lười — tránh trap method `list` che builtin

from sqlalchemy.orm import Session

from ..models import Product


class ProductRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    SORTABLE = {"price": Product.price, "stock": Product.stock, "id": Product.id}

    def list(
        self,
        *,
        category_id: int | None = None,   # service resolve tên → id (tránh lower() trong SQL)
        keyword: str | None = None,       # tìm trong tên sản phẩm (bài Filtering tuần 3)
        min_price: float | None = None,
        max_price: float | None = None,
        in_stock_only: bool = False,
        sort_by: str = "id",
        order: str = "asc",
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Product], int]:
        query = self.db.query(Product)
        if category_id is not None:
            # filter bằng KHÓA NGOẠI (index) — chuẩn production hơn so tên bằng LIKE
            query = query.filter(Product.category_id == category_id)
        if keyword:
            # LIKE %keyword% — tìm gần đúng. Production-scale: full-text index / Elasticsearch
            query = query.filter(Product.name.ilike(f"%{keyword.strip()}%"))
        if min_price is not None:
            query = query.filter(Product.price >= min_price)
        if max_price is not None:
            query = query.filter(Product.price <= max_price)
        if in_stock_only:
            query = query.filter(Product.stock > 0)

        total = query.count()
        column = self.SORTABLE.get(sort_by, Product.id)
        query = query.order_by(column.desc() if order == "desc" else column.asc())
        return query.offset(offset).limit(limit).all(), total

    def get(self, product_id: int) -> Product | None:
        return self.db.get(Product, product_id)

    def create(self, category_id: int, **fields) -> Product:
        product = Product(category_id=category_id, **fields)
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def save(self, product: Product) -> Product:
        self.db.commit()
        self.db.refresh(product)
        return product

    def delete(self, product: Product) -> None:
        self.db.delete(product)
        self.db.commit()

    def low_stock(self, threshold: int) -> list[Product]:
        """Sắp theo ít hàng nhất trước — phục vụ câu hỏi 'Kho nào sắp hết hàng?'."""
        return (
            self.db.query(Product)
            .filter(Product.stock <= threshold)
            .order_by(Product.stock.asc())
            .all()
        )

    def search_keyword(self, keyword: str, limit: int = 5) -> list[Product]:
        """Tìm nhanh cho tool của agent (không phân trang)."""
        return (
            self.db.query(Product)
            .filter(Product.name.ilike(f"%{keyword.strip()}%"))
            .limit(limit)
            .all()
        )
