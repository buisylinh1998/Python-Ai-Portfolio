"""Schemas ngân sách."""
from pydantic import BaseModel, ConfigDict, Field


class BudgetCreate(BaseModel):
    """POST /budgets — pattern chặn dạng ở schema (sai dạng → 422),
    tháng 13/00 → service chặn tiếp (400). Hai lớp hợp lệ và khác nhiệm vụ."""

    month: str = Field(pattern=r"^\d{4}-\d{2}$", examples=["2026-12"])
    amount: float = Field(gt=0, description="Ngân sách VND — phải > 0")


class BudgetUpdate(BaseModel):
    """PUT /budgets/{month} — chỉ đổi số tiền."""

    amount: float = Field(gt=0)


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    month: str
    amount: float


class BudgetStatus(BaseModel):
    """Kết quả so ngân sách với chi thực tế — đây là JSON client (frontend) vẽ progress bar."""

    month: str
    budget: float
    spent: float
    remaining: float
    percent: float
