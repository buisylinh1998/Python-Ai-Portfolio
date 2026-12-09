"""Endpoints sản phẩm — CRUD + lọc/tìm/phân trang + low-stock."""
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import ProductCreate, ProductOut, ProductPage, ProductUpdate
from ..services import ProductService
from .deps import get_current_admin, get_current_user

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", status_code=201, response_model=ProductOut, summary="Tạo sản phẩm (chỉ ADMIN)")
def create_product(
    payload: ProductCreate,
    user: User = Depends(get_current_admin),   # PHÂN QUYỀN: admin mới được ghi
    db: Session = Depends(get_db),
):
    return ProductService(db).create(payload)


@router.get("", response_model=ProductPage, summary="Danh sách: lọc + tìm + sắp + phân trang")
def list_products(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    category: str | None = Query(default=None),
    keyword: str | None = Query(default=None, description="tìm trong tên sản phẩm"),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = Query(default=False),
    sort_by: Literal["price", "stock", "id"] = Query(default="id"),
    order: Literal["asc", "desc"] = Query(default="asc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    items, total = ProductService(db).list(
        category=category, keyword=keyword, min_price=min_price, max_price=max_price,
        in_stock_only=in_stock_only, sort_by=sort_by, order=order, limit=limit, offset=offset,
    )
    return ProductPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/low-stock", summary="Sản phẩm sắp hết hàng (mặc định ≤5)")
def low_stock(
    threshold: int = Query(default=5, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ProductService(db).low_stock(threshold)


@router.get("/{product_id}", summary="Chi tiết — CÓ REDIS CACHE (cờ _cache: hit/miss)")
def get_product(
    product_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Gọi 2 lần liền trong Postman: lần 1 _cache="miss", lần 2 _cache="hit" → thấy Redis chạy
    return ProductService(db).detail(product_id)


@router.patch("/{product_id}", response_model=ProductOut, summary="Sửa một phần (chỉ ADMIN, tự invalidate cache)")
def update_product(
    product_id: int,
    payload: ProductUpdate,
    user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        from ..exceptions import ValidationError
        raise ValidationError("Cần ít nhất một trường để cập nhật")
    return ProductService(db).update(product_id, changes)


@router.delete("/{product_id}", response_model=ProductOut, summary="Xoá sản phẩm (chỉ ADMIN)")
def delete_product(
    product_id: int,
    user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return ProductService(db).delete(product_id)
