"""Schemas đơn hàng.

Điểm thiết kế đáng chú ý: client KHÔNG gửi giá tiền — chỉ gửi
product_id + quantity. GIÁ được server lấy từ bảng products lúc tạo đơn
(chống client tự định giá 1 đồng mua cả shop — lỗi bảo mật kinh điển).
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OrderCreateItem(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, description="Số lượng — tối thiểu 1")


class OrderCreate(BaseModel):
    items: list[OrderCreateItem] = Field(min_length=1, description="Danh sách sản phẩm mua")


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price: float


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    total: float
    status: str
    created_at: datetime
    items: list[OrderItemOut]
