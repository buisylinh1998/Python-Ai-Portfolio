"""Endpoints khoản chi (Level 3-5): CRUD + lọc + sắp + phân trang + thống kê.

Điểm mới so với bản Level 3:
    - MỌI endpoint cần token (Depends(get_current_user)) → Authorization
    - GET "" trả trang (pagination) thay vì toàn bộ danh sách
    - BackgroundTasks ghi audit log (bài 43)
"""
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..exceptions import ValidationError
from ..models import User
from ..schemas import ExpenseCreate, ExpenseOut, ExpensePage, ExpenseUpdate
from ..services import ExpenseService
from .deps import get_current_user

router = APIRouter(prefix="/expenses", tags=["expenses"])

# Audit log ghi ra file (đơn giản để học). Production: database/logging service.
AUDIT_FILE = Path(__file__).resolve().parents[2] / "data" / "audit.log"


def _write_audit(action: str, detail: str) -> None:
    try:
        AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with AUDIT_FILE.open("a", encoding="utf-8") as f:
            f.write(f"{date.today().isoformat()} {action} {detail}\n")
    except OSError:
        pass  # audit thất bại không được làm hỏng request chính


@router.post("", status_code=201, response_model=ExpenseOut, summary="Tạo khoản chi")
def create_expense(
    payload: ExpenseCreate,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    created = ExpenseService(db).add(user.id, payload)
    # Bài 43 — chạy SAU khi response đã trả về, client không phải chờ
    background.add_task(_write_audit, "create", f"user={user.id} id={created.id} amount={created.amount}")
    return created


@router.get("", response_model=ExpensePage, summary="Danh sách: lọc + sắp xếp + phân trang")
def list_expenses(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    category: str | None = Query(default=None, description="lọc theo tên danh mục"),
    min_amount: float | None = Query(default=None, ge=0),
    max_amount: float | None = Query(default=None, ge=0),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    sort_by: Literal["date", "amount", "id"] = Query(default="date"),
    order: Literal["asc", "desc"] = Query(default="desc"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    items, total = ExpenseService(db).list(
        user.id,
        category=category,
        min_amount=min_amount,
        max_amount=max_amount,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        order=order,
        limit=limit,
        offset=offset,
    )
    return ExpensePage(items=items, total=total, limit=limit, offset=offset)


@router.get("/stats", summary="Thống kê tổng + theo danh mục (?month=YYYY-MM)")
def expense_stats(
    month: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).stats(user.id, month=month)


@router.get("/monthly", summary="Chuỗi tổng chi theo từng tháng (vẽ biểu đồ dùng được ngay)")
def monthly_series(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ExpenseService(db).monthly_series(user.id)


@router.get("/{expense_id}", response_model=ExpenseOut, summary="Chi tiết 1 khoản")
def get_expense(
    expense_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ExpenseService(db).get(user.id, expense_id)


@router.put("/{expense_id}", response_model=ExpenseOut, summary="Cập nhật (phải gửi đủ amount + category)")
def replace_expense(
    expense_id: int,
    payload: ExpenseCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Schema ExpenseCreate có amount + category BẮT BUỘC → client thiếu trường
    # đã bị Pydantic trả 422 trước khi vào đây — đúng chuẩn REST, không cần check tay.
    changes = payload.model_dump(exclude_unset=True)
    return ExpenseService(db).update(user.id, expense_id, changes)


@router.patch("/{expense_id}", response_model=ExpenseOut, summary="Sửa một phần")
def update_expense(
    expense_id: int,
    payload: ExpenseUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise ValidationError("Cần ít nhất một trường để cập nhật")
    return ExpenseService(db).update(user.id, expense_id, changes)


@router.delete("/{expense_id}", response_model=ExpenseOut, summary="Xoá (trả về khoản vừa xoá)")
def delete_expense(
    expense_id: int,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    removed = ExpenseService(db).delete(user.id, expense_id)
    background.add_task(_write_audit, "delete", f"user={user.id} id={removed.id}")
    return removed
