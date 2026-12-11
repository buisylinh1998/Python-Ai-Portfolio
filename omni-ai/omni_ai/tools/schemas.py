"""Schemas tools."""
from pydantic import BaseModel, Field


class ToolCallRequest(BaseModel):
    """Gọi tool trực tiếp. args là dict tự do — schema chi tiết của từng tool
    được Executor kiểm tra theo ToolDef.parameters (G3)."""

    args: dict = Field(default_factory=dict)


class ToolOut(BaseModel):
    name: str
    description: str
    permission: str          # free | user | admin | needs_approval
    parameters: dict


class PendingApproval(BaseModel):
    approval_id: str
    tool: str
    args: dict
    requested_by: int        # user_id người yêu cầu
    created_at: float        # timestamp (unix time)


class ToolResult(BaseModel):
    tool: str
    ok: bool
    result: dict | None = None
    error: str | None = None
    pending_approval: PendingApproval | None = None
