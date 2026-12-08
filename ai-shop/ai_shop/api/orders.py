"""Endpoints đơn hàng — nơi thấy TRANSACTION qua Postman:
tạo đơn mua nhiều hơn tồn kho → 400 và KHO KHÔNG BỊ TRỪ (rollback)."""
from fastapi import APIRouter, BackgroundTasks, Depends
from pathlib import Path
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import OrderCreate, OrderOut
from ..services import OrderService
from .deps import get_current_user

router = APIRouter(prefix="/orders", tags=["orders"])

AUDIT_FILE = Path(__file__).resolve().parents[2] / "data" / "orders.log"


def _write_audit(order_id: int, user_id: int, total: float) -> None:
    """BackgroundTasks (tuần 3/4): ghi log SAU khi response đi — client không chờ."""
    try:
        AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with AUDIT_FILE.open("a", encoding="utf-8") as f:
            f.write(f"order={order_id} user={user_id} total={total}\n")
    except OSError:
        pass


@router.post("", status_code=201, response_model=OrderOut, summary="Đặt hàng (transaction: đơn + items + trừ kho)")
def create_order(
    payload: OrderCreate,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = OrderService(db).create(user, payload)
    background.add_task(_write_audit, order.id, user.id, order.total)
    return order


@router.get("", response_model=list[OrderOut], summary="Đơn của tôi")
def my_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return OrderService(db).list_for_user(user)


@router.get("/{order_id}", response_model=OrderOut, summary="Chi tiết 1 đơn")
def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return OrderService(db).get(user, order_id)
