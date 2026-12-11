"""HUMAN APPROVAL (G3) — tool needs_approval không chạy ngay, chờ con người duyệt.

Lưu trữ in-memory demo (giống ai-shop). Production: lưu PostgreSQL (bảng
tool_approvals) để phiếu sống qua restart + nhiều instance thấy chung.
Quy tắc duyệt: CHÍNH người yêu cầu hoặc ADMIN.
"""
import asyncio
import logging
import time
import uuid

from ..core.exceptions import AuthError, NotFoundError

logger = logging.getLogger(__name__)

_PENDING: dict[str, dict] = {}
_APPROVED_LOG: list[dict] = []   # lịch sử đã duyệt (audit đơn giản)


def create_pending(tool: str, args: dict, user_id: int) -> str:
    approval_id = uuid.uuid4().hex[:12]
    _PENDING[approval_id] = {
        "tool": tool,
        "args": args,
        "requested_by": user_id,
        "created_at": time.time(),
    }
    logger.info("[Approval] tạo phiếu %s: %s %s (bởi user %s)", approval_id, tool, args, user_id)
    return approval_id


def get_pending(approval_id: str) -> dict:
    req = _PENDING.get(approval_id)
    if req is None:
        raise NotFoundError(f"Không tìm thấy phiếu duyệt {approval_id}")
    return {"approval_id": approval_id, **req}


def _assert_can_decide(req: dict, user) -> None:
    # chỉ CHÍNH người yêu cầu hoặc ADMIN được duyệt/từ chối
    if user.id != req["requested_by"] and user.role != "admin":
        raise AuthError("Chỉ người yêu cầu hoặc admin mới được duyệt phiếu này")


async def approve(approval_id: str, user, handler, db) -> dict:
    """Duyệt phiếu → THỰC THI handler tool (async — handler có thể gọi ngoài).
    Phiếu bị pop ngay khi duyệt → duyệt lần 2 = 404 (không thực thi trùng)."""
    req = get_pending(approval_id)
    _assert_can_decide(req, user)
    _PENDING.pop(approval_id)

    outcome = handler(db=db, user=user, **req["args"])
    if asyncio.iscoroutine(outcome):
        outcome = await outcome
    record = {"approval_id": approval_id, "tool": req["tool"], "args": req["args"],
              "approved_by": user.id, "result": outcome, "approved_at": time.time()}
    _APPROVED_LOG.append(record)
    from .registry import TOOL_REGISTRY
    from ..security.audit import audit
    audit(db, user.id, "approval_approved",
          f"{approval_id} {req['tool']} {req['args']} → {str(outcome)[:200]}")
    logger.info("[Approval] ĐÃ DUYỆT %s bởi user %s → %s", approval_id, user.id, outcome)
    return {"approval_id": approval_id, "status": "approved", "result": outcome}


def reject(approval_id: str, user, db=None) -> dict:
    req = get_pending(approval_id)
    _assert_can_decide(req, user)
    _PENDING.pop(approval_id)
    if db is not None:
        from ..security.audit import audit
        audit(db, user.id, "approval_rejected", f"{approval_id} {req['tool']} {req['args']}")
    logger.info("[Approval] TỪ CHỐI %s bởi user %s", approval_id, user.id)
    return {"approval_id": approval_id, "status": "rejected", "tool": req["tool"]}


def list_pending(user, is_admin: bool) -> list[dict]:
    out = []
    for approval_id, req in _PENDING.items():
        if is_admin or req["requested_by"] == user.id:
            out.append({"approval_id": approval_id, **req})
    return out
