"""Thống kê kinh doanh — nguồn số liệu cho dashboard VÀ cho AI Agent.

MỌI câu hỏi kiểu "Sản phẩm nào bán chạy nhất?", "Doanh thu tháng này thay
đổi thế nào?" đều chảy về ĐÂY. Agent không tự bịa số — nó gọi tool chạy
service này (xem agent_service).

CACHE: kết quả tổng hợp tốn vài query — cache 60s trong Redis, xoá khi
có đơn mới (order_service.create). TTL ngắn vì số liệu kinh doanh cần
tương đối "số nóng".
"""
from __future__ import annotations  # annotation lười — tránh trap method che builtin

from ..core import cache
from ..repositories import OrderRepository, ProductRepository


class StatsService:
    def __init__(self, db) -> None:
        self.orders = OrderRepository(db)
        self.products = ProductRepository(db)

    def revenue_by_month(self) -> list[dict]:
        """Doanh thu theo từng tháng — chuỗi cho biểu đồ.
        Production-scale: SELECT DATE_FORMAT(created_at,'%Y-%m'), SUM(total)
        ... GROUP BY — dữ liệu nhỏ tính Python-side cho dễ đọc."""
        cached = cache.get_json("shop:stats:revenue")
        if cached is not None:
            return cached

        by_month: dict[str, float] = {}
        for order in self.orders.all_orders():
            month = order.created_at.strftime("%Y-%m")
            by_month[month] = by_month.get(month, 0.0) + order.total

        result = [{"month": m, "revenue": round(v, 2)} for m, v in sorted(by_month.items())]
        cache.set_json("shop:stats:revenue", result, ttl_seconds=60)
        return result

    def top_products(self, limit: int = 5) -> list[dict]:
        """Bảng xếp hạng bán chạy: gom số lượng bán từ order_items."""
        counter: dict[int, int] = {}
        revenue: dict[int, float] = {}
        for order in self.orders.all_orders():
            for item in order.items:
                counter[item.product_id] = counter.get(item.product_id, 0) + item.quantity
                revenue[item.product_id] = (
                    revenue.get(item.product_id, 0.0) + item.unit_price * item.quantity
                )

        ranked = []
        for product_id, quantity in sorted(counter.items(), key=lambda kv: -kv[1])[:limit]:
            product = self.products.get(product_id)
            if product is None:
                continue  # sản phẩm đã bị xoá — đơn cũ vẫn giữ dữ liệu giá riêng
            ranked.append({
                "product": product.name,
                "quantity_sold": quantity,
                "revenue": round(revenue.get(product_id, 0.0), 2),
            })
        return ranked

    def low_stock(self, threshold: int = 5) -> list[dict]:
        """Sản phẩm sắp hết hàng — câu hỏi kho của agent trỏ về đây."""
        return [
            {"id": p.id, "name": p.name, "stock": p.stock, "category": p.category}
            for p in self.products.low_stock(threshold)
        ]

    def summary(self, top_limit: int = 5, stock_threshold: int = 5) -> dict:
        """Gói đủ 3 loại số liệu — tool 'get_sales_stats' của agent gọi 1 phát đủ dùng."""
        return {
            "revenue_by_month": self.revenue_by_month(),
            "top_products": self.top_products(top_limit),
            "low_stock": self.low_stock(stock_threshold),
        }
