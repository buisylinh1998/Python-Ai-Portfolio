"""Repository ngân sách — mọi truy vấn bảng budgets nằm ở đây (giống expense_repository)."""
from sqlalchemy.orm import Session

from ..models import Budget


class BudgetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_user_month(self, user_id: int, month: str) -> Budget | None:
        return (
            self.db.query(Budget)
            .filter(Budget.user_id == user_id, Budget.month == month)
            .first()
        )

    def list_for_user(self, user_id: int) -> list[Budget]:
        return (
            self.db.query(Budget)
            .filter(Budget.user_id == user_id)
            .order_by(Budget.month.desc())
            .all()
        )

    def create(self, user_id: int, month: str, amount: float) -> Budget:
        budget = Budget(user_id=user_id, month=month, amount=amount)
        self.db.add(budget)
        self.db.commit()
        self.db.refresh(budget)
        return budget

    def save(self, budget: Budget) -> Budget:
        self.db.commit()
        self.db.refresh(budget)
        return budget
