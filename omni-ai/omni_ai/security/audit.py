"""AUDIT helper — ghi nhật ký KHÔNG BAO GIỜ làm gãy nghiệp vụ (try/except + rollback).

Dùng: audit(db, user_id, "action_name", "chi tiết")
Wire tại: tools/executor (mỗi lần chạy tool) · tools/approvals (duyệt/từ chối)
          · auth admin delete_user · documents upload/delete
"""
import logging

from sqlalchemy.orm import Session

from .models import AuditLog

logger = logging.getLogger(__name__)


def audit(db: Session, user_id: int | None, action: str, detail: str = "") -> None:
    try:
        db.add(AuditLog(user_id=user_id, action=action, detail=str(detail)[:500]))
        db.commit()
    except Exception as e:                    # noqa: BLE001 — audit phải im lặng khi lỗi
        db.rollback()
        logger.warning("[Audit] ghi nhật ký thất bại (bỏ qua): %s", e)
