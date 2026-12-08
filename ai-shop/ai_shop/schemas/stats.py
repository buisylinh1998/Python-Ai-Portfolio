"""Schemas thống kê kinh doanh — dữ liệu mà AI Agent sẽ lấy để trả lời
"Sản phẩm nào bán chạy nhất?", "Doanh thu tháng này thay đổi thế nào?"."""
from pydantic import BaseModel


class RevenuePoint(BaseModel):
    """1 điểm trên biểu đồ doanh thu: tháng + tổng tiền."""

    month: str        # "2026-12"
    revenue: float


class TopProduct(BaseModel):
    """1 dòng bảng xếp hạng bán chạy: sản phẩm + số lượng bán."""

    product: str
    quantity_sold: int
    revenue: float


class StatsResponse(BaseModel):
    """Gói đầy đủ để vẽ dashboard / để agent dùng làm số liệu nguồn."""

    revenue_by_month: list[RevenuePoint]
    top_products: list[TopProduct]
    low_stock: list[dict]
