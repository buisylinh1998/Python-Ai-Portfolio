"""Repository khoản chi (Level 4, bài 30-35): truy vấn + lọc + sắp + phân trang.

Điểm quan trọng nhất file này: MỌI truy vấn đều lọc `Expense.user_id == …`
→ Authorization (Level 5, bài 41). Không ai thấy expense của người khác,
ngay cả khi tự tay gõ id của người khác vào URL.
"""
from __future__ import annotations  # annotation thành chuỗi đánh giá lười — tránh
# trap: method `list` ở dưới che mất builtin `list` khiến `list[Expense]` lỗi lúc load

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import Category, Expense

# whitelist cột được phép sắp xếp (bài 35) — chặn client gửi cột lạ
SORTABLE = {
    "date": Expense.date,
    "amount": Expense.amount,
    "id": Expense.id,
}


class ExpenseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(
        self,
        user_id: int,
        *,
        category: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: str = "date",
        order: str = "desc",
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Expense], int]:
        """Trả về (danh sách 1 trang, tổng số dòng khớp filter) — bài 34+35."""
        query = (
            self.db.query(Expense)
            .join(Category, Expense.category_id == Category.id)  # JOIN để lọc theo TÊN danh mục
            .filter(Expense.user_id == user_id)
        )
        if category is not None:
            query = query.filter(func.lower(Category.name) == category.strip().lower())
        if min_amount is not None:
            query = query.filter(Expense.amount >= min_amount)
        if max_amount is not None:
            query = query.filter(Expense.amount <= max_amount)
        if date_from is not None:
            query = query.filter(Expense.date >= date_from)
        if date_to is not None:
            query = query.filter(Expense.date <= date_to)

        total = query.count()

        column = SORTABLE.get(sort_by, Expense.date)
        query = query.order_by(
            column.desc() if order == "desc" else column.asc(),
            Expense.id.desc(),  # tie-breaker: cùng ngày thì mới lên trước
        )
        rows = query.offset(offset).limit(limit).all()
        return rows, total

    def get(self, expense_id: int, user_id: int) -> Expense | None:
        return (
            self.db.query(Expense)
            .filter(Expense.id == expense_id, Expense.user_id == user_id)
            .first()
        )

    def create(
        self,
        user_id: int,
        category_id: int,
        *,
        amount: float,
        note: str,
        payment_method: str = "",
        expense_date: date,
    ) -> Expense:
        expense = Expense(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            note=note,
            payment_method=payment_method,
            date=expense_date,
        )
        self.db.add(expense)
        self.db.commit()
        self.db.refresh(expense)
        return expense

    def save(self, expense: Expense) -> Expense:
        """Lưu thay đổi đã setattr trên object (dùng cho update)."""
        self.db.commit()
        self.db.refresh(expense)
        return expense

    def delete(self, expense: Expense) -> None:
        self.db.delete(expense)
        self.db.commit()

    def all_for_user(self, user_id: int) -> list[Expense]:
        """Toàn bộ expense của user — dùng cho thống kê/AI.

        Với dữ liệu nhỏ load về Python tính là đủ; khi dữ liệu lớn hãy chuyển
        sang GROUP BY trong SQL (func.sum + group_by) — comment này chính là
        câu trả lời phỏng vấn cho "optimization".
        """
        return (
            self.db.query(Expense)
            .filter(Expense.user_id == user_id)
            .order_by(Expense.date, Expense.id)
            .all()
        )
