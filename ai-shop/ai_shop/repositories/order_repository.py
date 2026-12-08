"""Repository đơn hàng — TRÂN TIM của bài TRANSACTION (tuần 3).

Tạo 1 đơn hàng = nhiều thao tác PHẢI THÀNH CÔNG CÙNG LÚC hoặc KHÔNG CÁI NÀO:
    1. tạo dòng orders
    2. tạo các dòng order_items (mỗi sản phẩm mua 1 dòng)
    3. TRỪ stock của từng sản phẩm trong bảng products

Nếu trừ stock bước 3 bị lỗi giữa chừng mà không có transaction → đơn đã tạo
nhưng kho chưa trừ = bán "vô sinh" hàng không có. SQLAlchemy session giải quyết:
MỌI thay đổi chỉ thật sự ghi DB khi gọi commit() — lỗi trước đó → rollback()
→ DB về đúng trạng thái cũ, như chưa có chuyện gì xảy ra.
"""
from sqlalchemy.orm import Session

from ..models import Order, OrderItem, Product


class OrderRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_order(
        self,
        user_id: int,
        purchased: list[tuple[Product, int]],   # [(product, số lượng mua), ...]
        unit_prices: dict[int, float],           # product_id → giá LÚC MUA
    ) -> Order:
        """Ghi đơn + items + trừ stock — MỘT commit duy nhất (= 1 transaction).

        Thứ tự hành động:
            add() các object vào session  ← chỉ "chớp" vào bút toán, chưa ghi DB
            trừ stock trên object Product ← cũng vậy
            commit()                      ← ĐÂY mới là ranh giới: tất-cả-hoặc-không-cái-gì
        Nếu commit() raise (vd DB chết giữa đường) → rollback trong except → sạch.
        """
        order = Order(user_id=user_id, total=0)
        total = 0.0
        try:
            self.db.add(order)
            self.db.flush()  # flush = đẩy SQL nhưng CHƯA commit → lấy order.id để gắn items

            for product, quantity in purchased:
                item = OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    quantity=quantity,
                    unit_price=unit_prices[product.id],
                )
                self.db.add(item)
                product.stock -= quantity          # TRỪ TỒN KHO — trong cùng transaction
                total += unit_prices[product.id] * quantity

            order.total = total
            self.db.commit()
            self.db.refresh(order)
            return order
        except Exception:
            self.db.rollback()                     # ← hoá giải mọi thay đổi, DB về trạng thái cũ
            raise

    def list_for_user(self, user_id: int) -> list[Order]:
        """Đơn của 1 user — Authorization: mỗi user chỉ thấy đơn của mình."""
        return (
            self.db.query(Order)
            .filter(Order.user_id == user_id)
            .order_by(Order.created_at.desc())
            .all()
        )

    def get_for_user(self, order_id: int, user_id: int) -> Order | None:
        return (
            self.db.query(Order)
            .filter(Order.id == order_id, Order.user_id == user_id)
            .first()
        )

    def all_orders(self) -> list[Order]:
        """Toàn bộ đơn — nguồn số liệu doanh thu cho stats/AI (dữ liệu nhỏ: tính Python-side;
        production-scale chuyển sang GROUP BY trong SQL — xem stats_service)."""
        return self.db.query(Order).order_by(Order.created_at).all()
