"""Endpoints ngân sách — mỏng như mọi router khác: nhận HTTP → gọi service → trả."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import BudgetCreate, BudgetOut, BudgetStatus, BudgetUpdate
from ..services import BudgetService
from .deps import get_current_user

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.post("", status_code=201, response_model=BudgetOut, summary="Đặt ngân sách cho 1 tháng")
def create_budget(
    payload: BudgetCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return BudgetService(db).set(user.id, payload.month, payload.amount)


@router.put("/{month}", response_model=BudgetOut, summary="Sửa số tiền ngân sách của 1 tháng")
def replace_budget(
    month: str,
    payload: BudgetUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return BudgetService(db).update(user.id, month, payload.amount)


@router.get("", response_model=list[BudgetOut], summary="Danh sách ngân sách đã đặt")
def list_budgets(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return BudgetService(db).list(user.id)


@router.get("/status", response_model=BudgetStatus, summary="Ngân sách vs chi thực tế của 1 tháng")
def budget_status(
    month: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return BudgetService(db).status(user.id, month)
