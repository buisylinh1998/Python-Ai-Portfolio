"""Nghiệp vụ ngân sách — minh hoạ TÁI SỬ DỤNG tầng có sẵn.

Điểm đáng học nhất của file này: status() KHÔNG tự tính tổng chi — nó gọi
ExpenseService.stats() có sẵn từ Level 3. Một nghiệp vụ, nhiều nơi dùng:
stats phục vụ cả endpoint thống kê lẫn tính năng ngân sách. Đó là phần
thưởng của việc tách service khỏi api.
"""
import re

from ..exceptions import NotFoundError, ValidationError
from ..models import Budget
from ..repositories import BudgetRepository
from .expense_service import ExpenseService

_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


class BudgetService:
    def __init__(self, db) -> None:
        self.budgets = BudgetRepository(db)
        self.expenses = ExpenseService(db)

    @staticmethod
    def _require_valid_month(month: str) -> None:
        # Regex chặn dạng + chặn tháng 00/13 (schema chỉ chặn dạng, service chặn NGHIỆP VỤ)
        if not _MONTH_RE.fullmatch(month) or not (1 <= int(month[5:7]) <= 12):
            raise ValidationError('month phải dạng "YYYY-MM" và tháng 01-12, ví dụ "2026-12"')

    def _require_budget(self, user_id: int, month: str) -> Budget:
        budget = self.budgets.get_for_user_month(user_id, month)
        if budget is None:
            raise NotFoundError(f"Chưa đặt ngân sách cho tháng {month}")
        return budget

    def set(self, user_id: int, month: str, amount: float) -> Budget:
        """Đặt ngân sách lần đầu — trùng tháng → báo lỗi, hướng sang PUT."""
        self._require_valid_month(month)
        if self.budgets.get_for_user_month(user_id, month) is not None:
            raise ValidationError(f"Tháng {month} đã có ngân sách — dùng PUT /budgets/{month} để sửa")
        return self.budgets.create(user_id, month, amount)

    def update(self, user_id: int, month: str, amount: float) -> Budget:
        """Sửa số tiền ngân sách của 1 tháng đã đặt."""
        self._require_valid_month(month)
        budget = self._require_budget(user_id, month)
        budget.amount = amount
        return self.budgets.save(budget)

    def list(self, user_id: int) -> list[Budget]:
        return self.budgets.list_for_user(user_id)

    def status(self, user_id: int, month: str) -> dict:
        """So ngân sách với chi thực tế — số chi lấy từ ExpenseService (không tính lại)."""
        self._require_valid_month(month)
        budget = self._require_budget(user_id, month)
        spent = self.expenses.stats(user_id, month=month)["total"]
        remaining = budget.amount - spent
        percent = spent / budget.amount * 100 if budget.amount else 0.0
        return {
            "month": month,
            "budget": budget.amount,
            "spent": spent,
            "remaining": round(remaining, 2),
            "percent": round(percent, 1),
        }
