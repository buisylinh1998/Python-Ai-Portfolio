"""Router tools — danh sách, gọi trực tiếp, duyệt phiếu."""
from fastapi import APIRouter, Depends

from ..core.database import get_db
from ..core.exceptions import NotFoundError
from ..security.deps import get_current_admin, get_current_user
from ..auth.models import User
from . import approvals
from .executor import execute
from .registry import TOOL_REGISTRY
from .schemas import ToolCallRequest, ToolResult

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("", summary="Danh sách tool trong registry (tên, quyền, schema)")
def list_tools(user: User = Depends(get_current_user)):
    return [
        {
            "name": t.name,
            "description": t.description,
            "permission": t.permission,
            "parameters": t.parameters,
        }
        for t in TOOL_REGISTRY.values()
    ]


@router.post("/{tool_name}/execute", response_model=ToolResult,
             summary="Gọi tool trực tiếp (permission gate + timeout + retry + approval)")
async def execute_tool(
    tool_name: str,
    payload: ToolCallRequest,
    user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    return await execute(tool_name, payload.args, user, db)


@router.get("/approvals", summary="Danh sách phiếu chờ duyệt (admin: tất cả; user: của mình)")
def list_approvals(user: User = Depends(get_current_admin)):
    return approvals.list_pending(user, is_admin=True)


@router.post("/approvals/{approval_id}/approve", summary="✅ Duyệt phiếu → thực thi tool")
async def approve_tool(approval_id: str, user: User = Depends(get_current_user), db=Depends(get_db)):
    tool = approvals.get_pending(approval_id)["tool"]
    handler = TOOL_REGISTRY[tool].handler
    return await approvals.approve(approval_id, user, handler, db)


@router.post("/approvals/{approval_id}/reject", summary="🚫 Từ chối phiếu")
def reject_tool(approval_id: str, user: User = Depends(get_current_user), db=Depends(get_db)):
    return approvals.reject(approval_id, user, db)


@router.get("/approvals/{approval_id}", summary="Xem phiếu")
def get_approval(approval_id: str, user: User = Depends(get_current_user)):
    req = approvals.get_pending(approval_id)
    if req["requested_by"] != user.id and user.role != "admin":
        raise NotFoundError(f"Không tìm thấy phiếu duyệt {approval_id}")
    return req
