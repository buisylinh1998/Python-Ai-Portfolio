"""TOOL EXECUTOR — CỔNG DUY NHẤT để chạy tool (permission gate + timeout + audit).

Mọi đường chạy tool (gọi trực tiếp qua API giờ này, hoặc agent G7 sau này)
đều PHẢI đi qua execute() — nhờ vậy permission/timeout/audit không thể bị bỏ qua.
"""
import asyncio
import logging
import time

from ..core.exceptions import AuthError, NotFoundError, PermissionDenied, ToolExecutionError, ValidationError
from ..security.audit import audit
from .approvals import create_pending
from .registry import TOOL_REGISTRY, ToolDef

logger = logging.getLogger(__name__)

TOOL_TIMEOUT_SECONDS = 15


def _check_permission(tool: ToolDef, user_role: str) -> None:
    required = tool.permission
    if required == "needs_approval":
        return  # không chặn ở đây — executor sẽ tạo phiếu thay vì chạy
    rank = {"free": 0, "user": 1, "admin": 2}
    if rank.get(user_role, 0) < rank.get(required, 0):
        raise PermissionDenied(
            f"Tool '{tool.name}' yêu cầu quyền '{required}' (bạn là '{user_role}')"
        )


async def execute(tool_name: str, args: dict, user, db) -> dict:
    """Chạy tool theo tên. Trả ToolResult-dict (ok/error/pending_approval)."""
    tool = TOOL_REGISTRY.get(tool_name)
    if tool is None:
        raise ValidationError(f"Tool '{tool_name}' không tồn tại. Danh sách: GET /tools")

    if tool.permission == "needs_approval":
        # HUMAN APPROVAL: KHÔNG chạy — tạo phiếu, trả về cho con người duyệt
        approval_id = create_pending(tool.name, args, user.id)
        logger.info("[Executor] %s cần duyệt → phiếu %s", tool_name, approval_id)
        return {
            "tool": tool.name, "ok": True,
            "pending_approval": {
                "approval_id": approval_id, "tool": tool.name,
                "args": args, "requested_by": user.id,
                "created_at": time.time(),
            },
        }

    _check_permission(tool, user.role)

    started = time.perf_counter()
    last_error: Exception | None = None
    for attempt in (1, 2):   # retry 1 lần cho lỗi tạm thời (mục 6: timeout/retry)
        try:
            result = await asyncio.wait_for(
                tool.handler(db=db, user=user, **args), timeout=TOOL_TIMEOUT_SECONDS
            )
            elapsed = round((time.perf_counter() - started) * 1000, 1)
            logger.info("[Executor] %s OK (%sms)", tool_name, elapsed)
            audit(db, user.id, "tool_execute", f"{tool.name} attempt={attempt}")
            return {"tool": tool.name, "ok": True, "result": result,
                    "elapsed_ms": elapsed, "attempt": attempt}
        except (ValidationError, PermissionDenied, AuthError, NotFoundError):
            raise                                   # lỗi nghiệp vụ → để main.py dịch
        except (TimeoutError, asyncio.TimeoutError) as e:
            last_error = e
            logger.warning("[Executor] %s timeout lần %d", tool_name, attempt)
        except Exception as e:                       # noqa: BLE001 — biên giới tool
            last_error = e
            logger.warning("[Executor] %s lỗi lần %d: %s", tool_name, attempt, e)

    raise ToolExecutionError(f"Tool '{tool_name}' thất bại sau retry: {last_error}")
