"""SEED — nạp dữ liệu demo để stats/AI có số liệu mà không phải tạo tay bằng Postman.

Chạy 1 lần sau khi API/database sẵn sàng (trong container):
    cd ai-shop && python seed.py

Nội dung: 4 danh mục, 8 sản phẩm (2 món tồn kho thấp), 1 user demo,
đơn hàng trải 3 tháng gần nhất (để biểu đồ doanh thu có đường), 2 tài liệu
nội bộ cho RAG. Chạy lại KHÔNG sinh trùng (check tồn tại trước khi thêm).
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from ai_shop.core.database import Base, SessionLocal, engine
from ai_shop.core.security import hash_password
from ai_shop.models import (
    Category, Document, Order, OrderItem, Product, User,
    DEFAULT_CATEGORIES,
)
from ai_shop.repositories import CategoryRepository

PRODUCTS = [
    # (name, price, stock, category, description)
    ("Tai nghe Bluetooth ANC", 1_200_000, 45, "Điện tử", "Chống ồn chủ động, pin 30 giờ"),
    ("Chuột gaming RGB", 850_000, 32, "Điện tử", "Cảm biến 16.000 DPI"),
    ("Bàn phím cơ 87 keys", 1_500_000, 4, "Điện tử", "Switch đỏ, keycap PBT"),      # low stock
    ("Nồi chiên không dầu 5L", 2_890_000, 12, "Gia dụng", "8 chế độ nấu sẵn"),
    ("Máy xay sinh tố đa năng", 990_000, 25, "Gia dụng", "2 cối xay, lưỡi thép"),
    ("Áo thun cotton nam", 180_000, 3, "Thời trang", "100% cotton, form regular"),   # low stock
    ("Quần jean slim fit", 450_000, 20, "Thời trang", "Denim co giãn"),
    ("Sách: Python cơ bản", 250_000, 40, "Sách", "Giáo trình 350 trang có bài tập"),
]

DOCUMENTS = [
    ("Chính sách hoàn tiền", (
        "Chính sách hoàn tiền nội bộ:\n"
        "1. Khách hàng được hoàn tiền 100% trong vòng 7 ngày kể từ ngày nhận hàng.\n"
        "2. Sản phẩm phải còn nguyên tem mác, chưa qua sử dụng.\n"
        "3. Hoàn tiền qua chuyển khoản trong 3-5 ngày làm việc sau khi duyệt yêu cầu.\n"
        "4. Sản phẩm lỗi từ nhà sản xuất: hoàn tiền bất kể thời gian trong 30 ngày.\n"
        "5. Mọi yêu cầu hoàn tiền gửi qua email support@shop.local kèm ảnh sản phẩm."
    )),
    ("Hướng dẫn vận chuyển", (
        "Quy trình vận chuyển:\n"
        "1. Đơn nội thành Hồ Chí Minh: giao trong 24 giờ.\n"
        "2. Đơn ngoại thành và tỉnh: 2-4 ngày làm việc.\n"
        "3. Miễn phí vận chuyển cho đơn hàng từ 500.000đ.\n"
        "4. Hàng dễ vỡ (kính, gốm) được đóng thùng xốp chuyên dụng."
    )),
]

DEMO_EMAIL = "admin@example.com"
DEMO_PASSWORD = "password123"


def seed() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        # ---- danh mục ----
        CategoryRepository(db).seed_defaults()
        categories = {c.name: c for c in db.query(Category).all()}

        # ---- user demo (admin — để test Postman đủ quyền) ----
        user = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if user is None:
            user = User(email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD), role="admin")
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"✓ User demo (admin): {DEMO_EMAIL} / {DEMO_PASSWORD}")

        # ---- sản phẩm ----
        created_products = []
        for name, price, stock, cat, desc in PRODUCTS:
            if db.query(Product).filter(Product.name == name).first():
                continue
            product = Product(
                name=name, price=price, stock=stock,
                description=desc, category_id=categories[cat].id,
            )
            db.add(product)
            created_products.append((product, price))
        db.commit()
        print(f"✓ Sản phẩm: thêm {len(created_products)}/{len(PRODUCTS)} (còn lại đã tồn tại)")

        # ---- đơn hàng 3 tháng gần nhất (random nhưng có 'trending': tai nghe bán chạy) ----
        all_products = db.query(Product).all()
        existing_orders = db.query(Order).count()
        if all_products and existing_orders == 0:
            today = datetime.now(timezone.utc)
            for month_offset in (2, 1, 0):                     # 2 tháng trước → tháng này
                for _ in range(4):                             # 4 đơn/tháng
                    picked = random.sample(all_products, k=random.randint(1, 3))
                    days_ago = month_offset * 30 + random.randint(1, 25)
                    order = Order(
                        user_id=user.id,
                        total=0,
                        created_at=today - timedelta(days=days_ago),
                    )
                    db.add(order)
                    db.flush()
                    total = 0.0
                    for product in picked:
                        quantity = random.randint(1, 3)
                        if product.name.startswith("Tai nghe"):
                            quantity += 4                      # "trending" → đứng top bán chạy
                        db.add(OrderItem(
                            order_id=order.id, product_id=product.id,
                            quantity=quantity, unit_price=product.price,
                        ))
                        total += product.price * quantity
                    order.total = total
            db.commit()
            print("✓ Đơn hàng demo: 12 đơn trải 3 tháng (để biểu đồ doanh thu có hình)")

        # ---- tài liệu RAG ----
        for title, content in DOCUMENTS:
            if db.query(Document).filter(Document.title == title).first():
                continue
            db.add(Document(title=title, content=content, source="seed"))
        db.commit()
        print("✓ Tài liệu nội bộ: 2 (nguồn cho RAG)")

        print("\nXong! Chạy API rồi hỏi thử agent:  'Sản phẩm nào bán chạy nhất?'")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
