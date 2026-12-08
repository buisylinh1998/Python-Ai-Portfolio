"""Endpoints thống kê — số liệu dashboard, đồng thời là nguồn của tool get_sales_stats."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..services import StatsService
from .deps import get_current_user

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/revenue", summary="Doanh thu theo tháng (cache Redis 60s)")
def revenue(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return StatsService(db).revenue_by_month()


@router.get("/top-products", summary="Sản phẩm bán chạy")
def top_products(
    limit: int = Query(default=5, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return StatsService(db).top_products(limit)


@router.get("/low-stock", summary="Tồn kho thấp")
def low_stock(
    threshold: int = Query(default=5, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return StatsService(db).low_stock(threshold)


@router.get("/summary", summary="Gói tổng hợp (dashboard 1 phát đủ)")
def summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return StatsService(db).summary()
