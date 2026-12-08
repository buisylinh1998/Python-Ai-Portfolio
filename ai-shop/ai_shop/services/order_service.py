"""Nghiệp vụ đặt hàng — nơi TRANSACTION + LUẬT KINH DOANH gặp nhau.

FLOW POST /orders (đặt hàng):
    1. Đọc items client gửi: [{product_id, quantity}, ...]
    2. Với từng sản phẩm: load từ DB → kiểm tra
       ├─ không tồn tại        → ValidationError
       ├─ stock < số lượng mua → ValidationError "không đủ hàng"
       └─ OK → ghi nhận GIÁ TỪ DB (không tin giá client gửi!)
    3. Gọi OrderRepository.create_order() → MỘT transaction:
       tạo orders + order_items + trừ stock, commit tất cả hoặc rollback tất cả
    4. Xoá cache thống kê (doanh thu vừa thay đổi)

ĐIỂM BẢO MẬT đáng nhớ: total do SERVER tính từ giá trong DB. Nếu tin client
gửi giá → ai cũng sửa request mua iPhone giá 1đ (lỗi bảo mật kinh điển
của mọi shop thật — kể cả shop lớn từng dính).
"""
from ..core import cache
from ..exceptions import NotFoundError, ValidationError
from ..models import User
from ..repositories import OrderRepository, ProductRepository
from ..schemas import OrderCreate


class OrderService:
    def __init__(self, db) -> None:
        self.orders = OrderRepository(db)
        self.products = ProductRepository(db)

    def create(self, user: User, data: OrderCreate):
        purchased: list[tuple[object, int]] = []   # [(Product, quantity)]
        unit_prices: dict[int, float] = {}

        # ---- BƯỚC 2: kiểm tra từng sản phẩm TRƯỚC khi chạm transaction ----
        for item in data.items:
            product = self.products.get(item.product_id)
            if product is None:
                raise NotFoundError(f"Sản phẩm id={item.product_id} không tồn tại")
            if product.stock < item.quantity:
                raise ValidationError(
                    f"'{product.name}' chỉ còn {product.stock} — không đủ {item.quantity}"
                )
            purchased.append((product, item.quantity))
            unit_prices[product.id] = product.price   # GIÁ TỪ DB, không phải từ client

        # ---- BƯỚC 3: transaction duy nhất (xem order_repository.create_order) ----
        order = self.orders.create_order(user.id, purchased, unit_prices)

        # ---- BƯỚC 4: doanh thu thay đổi → cache thống kê cũ phải chết ----
        cache.delete_prefix("shop:stats:")
        return order

    def list_for_user(self, user: User):
        return self.orders.list_for_user(user.id)

    def get(self, user: User, order_id: int):
        order = self.orders.get_for_user(order_id, user.id)
        if order is None:
            raise NotFoundError(f"Không có đơn hàng id={order_id}")
        return order
