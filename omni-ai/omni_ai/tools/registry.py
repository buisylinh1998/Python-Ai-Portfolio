"""TOOL REGISTRY (G3) — danh bạ công cụ, khai báo 1 chỗ duy nhất.

Mỗi tool = ToolDef: tên + mô tả (LLM G7 đọc để chọn) + JSON schema tham số
+ permission + handler bất đồng bộ.

PERMISSION GATE — 4 mức, Executor là CHỖ DUY NHẤT kiểm tra:
    free            ai cũng gọi (chỉ đọc, vô hại: giờ, máy tính)
    user            mọi user ĐÃ ĐĂNG NHẬP (đọc dữ liệu công khai)
    admin           chỉ admin
    needs_approval  GHI ĐỔI/ảnh hưởng ngoài — KHÔNG chạy ngay:
                    tạo phiếu chờ, con người duyệt qua /tools/approvals/{id}
Thêm tool mới = thêm 1 ToolDef vào TOOL_REGISTRY — không sửa executor.
"""
import ast
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from ..integrations.base import http_get_json


@dataclass(frozen=True)
class ToolDef:
    name: str
    description: str
    permission: str                      # free | user | admin | needs_approval
    handler: Callable[..., Awaitable[dict]]
    parameters: dict = field(default_factory=dict)


# ---------- handlers ----------

async def _get_datetime(db=None, user=None, **args) -> dict:
    """Giờ hệ thống (UTC + giờ Việt Nam UTC+7) — không gọi ngoài."""
    from datetime import datetime, timedelta, timezone
    utc = datetime.now(timezone.utc)
    vn = utc + timedelta(hours=7)
    return {
        "utc": utc.isoformat(),
        "vietnam": vn.strftime("%Y-%m-%d %H:%M:%S") + " (UTC+7)",
    }


def _safe_eval_math(expression: str) -> float:
    """Máy tính AN TOÀN: chỉ cho phép số + toán tử qua AST.

    Vì sao không eval()? eval("__import__('os').system('rm -rf /')") chạy được
    → lỗ hổng chết người. Dùng ast.parse rồi DUYỆT cây: chỉ chấp nhận node
   .Expression/BinOp/UnaryOp/Constant và 4 phép toán được liệt kê.
    Bất kỳ node lạ (Name, Call, Attribute...) → ValidationError ngay.
    """
    import operator
    from ..core.exceptions import ValidationError

    allowed_operators = {
        ast.Add: operator.add, ast.Sub: operator.sub,
        ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Mod: operator.mod, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos,
    }

    def _eval_node(node) -> float:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in allowed_operators:
            return allowed_operators[type(node.op)](_eval_node(node.left), _eval_node(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in allowed_operators:
            return allowed_operators[type(node.op)](_eval_node(node.operand))
        raise ValidationError(f"Biểu thức chứa phần không được phép: {type(node).__name__}")

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ValidationError(f"Biểu thức toán không hợp lệ: {e}") from e
    return float(_eval_node(tree))


async def _calculator(db=None, user=None, **args) -> dict:
    expression = str(args.get("expression", "")).strip()
    if not expression:
        from ..core.exceptions import ValidationError
        raise ValidationError("Thiếu 'expression' — vd: '2 + 3 * 4'")
    started = time.perf_counter()
    result = _safe_eval_math(expression)
    return {"expression": expression, "result": result,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)}


async def _http_get_json(db=None, user=None, **args) -> dict:
    url = str(args.get("url", "")).strip()
    if not url:
        from ..core.exceptions import ValidationError
        raise ValidationError("Thiếu 'url'")
    data = await http_get_json(url)
    return {"url": url, "data": data}


async def _web_search(db=None, user=None, **args) -> dict:
    from ..web_research.service import research
    return await research(str(args.get("query", "")), max_results=5)


async def _register_webhook(db=None, user=None, **args) -> dict:
    """Tool GHI DỮ LIỆU demo (needs_approval): đăng ký webhook URL.
    Thực thi thật CHỈ xảy ra sau khi con người duyệt phiếu (xem approvals.py)."""
    url = str(args.get("url", "")).strip()
    if not url:
        from ..core.exceptions import ValidationError
        raise ValidationError("Thiếu 'url'")
    await asyncio.sleep(0.05)  # giả lập tác vụ ghi ngoài (production: POST tới hệ webhook)
    return {"registered": True, "url": url, "registered_at": time.time()}


import asyncio  # noqa: E402  (dùng ở _register_webhook)


# ---------- REGISTRY ----------

TOOL_REGISTRY: dict[str, ToolDef] = {
    t.name: t for t in (
        ToolDef(
            name="get_datetime",
            description="Lấy ngày giờ hiện tại (UTC và giờ Việt Nam).",
            permission="free",
            handler=_get_datetime,
            parameters={"type": "object", "properties": {}},
        ),
        ToolDef(
            name="calculator",
            description="Tính toán biểu thức toán học an toàn (+ - * / % **).",
            permission="free",
            handler=_calculator,
            parameters={
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "Biểu thức, vd '2+3*4'"}},
                "required": ["expression"],
            },
        ),
        ToolDef(
            name="http_get_json",
            description="Gọi GET một URL công khai và trả JSON (gọi API bên thứ ba).",
            permission="user",   # gọi ngoài internet → cần đăng nhập
            handler=_http_get_json,
            parameters={
                "type": "object",
                "properties": {"url": {"type": "string", "description": "URL http/https công khai"}},
                "required": ["url"],
            },
        ),
        ToolDef(
            name="web_search",
            description="Tìm kiếm thông tin trên Internet (Tavily), trả về nguồn + URL + ngày đăng nếu có.",
            permission="user",
            handler=_web_search,
            parameters={
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Cụm từ cần tìm"}},
                "required": ["query"],
            },
        ),
        ToolDef(
            name="register_webhook",
            description="ĐĂNG KÝ WEBHOOK (ghi dữ liệu) — luôn cần con người duyệt trước khi thực thi.",
            permission="needs_approval",
            handler=_register_webhook,
            parameters={
                "type": "object",
                "properties": {"url": {"type": "string", "description": "URL webhook cần đăng ký"}},
                "required": ["url"],
            },
        ),
    )
}
