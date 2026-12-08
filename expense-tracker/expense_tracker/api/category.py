"""Endpoints danh mục (Level 4, bài 32)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from ..schemas import CategoryCreate, CategoryOut
from ..services import CategoryService
from .deps import get_current_user

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut], summary="Danh sách danh mục")
def list_categories(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CategoryService(db).list()


@router.post("", status_code=201, response_model=CategoryOut, summary="Thêm danh mục mới")
def create_category(
    payload: CategoryCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CategoryService(db).create(payload.name)
