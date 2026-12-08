"""Schemas sản phẩm."""
import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    price: float = Field(gt=0, description="Giá bán VND — phải > 0")
    stock: int = Field(ge=0, description="Tồn kho — ≥ 0")
    category: str = Field(min_length=1, max_length=100, examples=["Điện tử"])


class ProductUpdate(BaseModel):
    """PATCH — mọi trường tuỳ chọn."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    category: str | None = Field(default=None, min_length=1, max_length=100)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    price: float
    stock: int
    category: str          # @property trả tên danh mục
    created_at: datetime.datetime


class ProductPage(BaseModel):
    """Kết quả phân trang + filter (giống ExpensePage của expense-tracker)."""

    items: list[ProductOut]
    total: int
    limit: int
    offset: int
