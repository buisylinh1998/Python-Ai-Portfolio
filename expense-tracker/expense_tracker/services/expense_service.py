"""Nghiệp vụ khoản chi (Level 2->4): orchestrate repository + luật nghiệp vụ.

Flow của MỖI thao tác:
    api.py  →  ExpenseService  →  ExpenseRepository  →  MySQL
Lý do service tồn tại "chung giữa": repo biết SQL nhưng không biết luật
("danh mục phải tồn tại", "amount > 0"), api biết HTTP nhưng không biết DB.
"""
from __future__ import annotations  # annotation đánh giá lười — tránh trap tên method che builtin

import re
from datetime import date

from ..exceptions import NotFoundError, ValidationError
from ..models import Expense
from ..repositories import CategoryRepository, ExpenseRepository
from ..schemas import ExpenseCreate

_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


class ExpenseService:
    def __init__(self, db) -> None:
        self.expenses = ExpenseRepository(db)
        self.categories = CategoryRepository(db)

    # ---------- helpers nội bộ ----------

    def _require_category_id(self, category_name: str) -> int:
        category = self.categories.get_by_name(category_name)
        if category is None:
            listed = ", ".join(c.name for c in self.categories.list())
            raise ValidationError(f"Danh mục '{category_name}' không tồn tại. Danh mục hiện có: {listed}")
        return category.id

    def _require_expense(self, user_id: int, expense_id: int) -> Expense:
        expense = self.expenses.get(expense_id, user_id)
        if expense is None:
            raise NotFoundError(f"Không có khoản chi nào với id={expense_id}")
        return expense

    # ---------- CRUD ----------

    def add(self, user_id: int, data: ExpenseCreate) -> Expense:
        category_id = self._require_category_id(data.category)
        return self.expenses.create(
            user_id,
            category_id,
            amount=data.amount,
            note=data.note.strip(),
            payment_method=data.payment_method.strip(),
            expense_date=data.date or date.today(),
        )

    def list(self, user_id: int, **filters) -> tuple[list[Expense], int]:
        return self.expenses.list(user_id, **filters)

    def get(self, user_id: int, expense_id: int) -> Expense:
        return self._require_expense(user_id, expense_id)

    def update(self, user_id: int, expense_id: int, changes: dict) -> Expense:
        expense = self._require_expense(user_id, expense_id)

        # "category" là TÊN → phải đổi thành id trước khi gán vào object
        if "category" in changes and changes["category"] is not None:
            changes["category_id"] = self._require_category_id(changes.pop("category"))

        for field, value in changes.items():
            if value is not None:
                setattr(expense, field, value)
        return self.expenses.save(expense)

    def delete(self, user_id: int, expense_id: int) -> Expense:
        expense = self._require_expense(user_id, expense_id)
        self.expenses.delete(expense)
        return expense

    # ---------- thống kê (Level 3 giữ lại, giờ theo user) ----------

    def stats(self, user_id: int, month: str | None = None) -> dict:
        if month is not None and not _MONTH_RE.fullmatch(month):
            raise ValidationError('month phải dạng "YYYY-MM", ví dụ "2026-12"')

        rows = self.expenses.all_for_user(user_id)
        if month is not None:
            rows = [e for e in rows if str(e.date).startswith(month)]

        by_category: dict[str, float] = {}
        for e in rows:
            by_category[e.category] = by_category.get(e.category, 0.0) + e.amount

        return {
            "month": month,
            "count": len(rows),
            "total": sum(e.amount for e in rows),
            "by_category": by_category,
        }

    def monthly_series(self, user_id: int) -> dict[str, float]:
        """{"2026-10": 1200000.0, "2026-11": 980000.0, ...} sắp theo tháng tăng dần."""
        totals: dict[str, float] = {}
        for e in self.expenses.all_for_user(user_id):
            month = str(e.date)[:7]
            totals[month] = totals.get(month, 0.0) + e.amount
        return dict(sorted(totals.items()))

    def monthly_by_category(self, user_id: int) -> dict[str, dict[str, float]]:
        """{"2026-11": {"food": 500000.0, "transport": 200000.0}, ...}."""
        result: dict[str, dict[str, float]] = {}
        for e in self.expenses.all_for_user(user_id):
            month = str(e.date)[:7]
            row = result.setdefault(month, {})
            row[e.category] = row.get(e.category, 0.0) + e.amount
        return dict(sorted(result.items()))
