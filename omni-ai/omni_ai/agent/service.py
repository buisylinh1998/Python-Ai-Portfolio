"""AGENT SERVICE — chạy graph, stream events về client (SSE).

STREAM: graph.astream(stream_mode="updates") yield {node_name: delta_state}
→ map thành SSE events minh bạch: client thấy agent đang ở node nào, chạy tool
gì, kết quả ra sao — rồi cuối cùng là answer.
"""
import json
import logging

from ..core.exceptions import LLMError
from ..intent.service import detect_intent
from ..observability.langfuse_hook import trace_agent
from .graph import build_graph

logger = logging.getLogger(__name__)


async def run_agent(db, user, goal: str, provider=None) -> dict:
    """Chạy trọn vẹn (không stream) → kết quả cuối + trace."""
    graph = build_graph(db, user, provider=provider)
    initial = {
        "goal": goal,
        "intent": detect_intent(goal),
        "retries": 0,
        "observations": [],
        "tool_trace": [],
        "tokens": {"prompt": 0, "completion": 0, "total": 0, "llm_calls": 0},
    }
    trace = trace_agent(goal)   # Langfuse (G9) — key trống → noop
    final = await graph.ainvoke(initial, {"recursion_limit": 12})
    result = _result(final)
    try:
        trace.update(output={"answer": result["answer"], "tool_trace": result["tool_trace"]})
    except Exception:                        # noqa: BLE001 — observability không làm gãy app
        pass
    return result


async def stream_agent_events(db, user, goal: str):
    """Yield events (dict) theo từng node — router bọc thành SSE."""
    graph = build_graph(db, user)
    initial = {
        "goal": goal,
        "intent": detect_intent(goal),
        "retries": 0,
        "observations": [],
        "tool_trace": [],
        "tokens": {"prompt": 0, "completion": 0, "total": 0, "llm_calls": 0},
    }
    merged: dict = dict(initial)
    final_state = merged
    async for update in graph.astream(initial, {"recursion_limit": 12}, stream_mode="updates"):
        for node_name, delta in update.items():
            if delta:
                merged.update(delta)
            summary = _summarize_node(node_name, delta or {})
            yield {"type": "node", "node": node_name, "summary": summary}
            if node_name == "respond" or (delta and delta.get("pending_approval")):
                final_state = merged
    yield {"type": "done", **_result(final_state or merged)}


def _summarize_node(node: str, delta: dict) -> str:
    if node == "plan":
        steps = delta.get("plan", [])
        return "lập kế hoạch " + " → ".join(s.get("tool") or "trả lời trực tiếp" for s in steps)
    if node == "execute":
        if delta.get("pending_approval"):
            return "chờ duyệt: " + delta["pending_approval"]["tool"]
        if delta.get("answer"):
            return "trả lời trực tiếp"
        return f"thực thi bước {delta.get('step_index', '?')}"
    if node == "reflect":
        return "reflect: " + ("cần thêm dữ liệu" if delta.get("needs_replan") else "đủ thông tin")
    if node == "respond":
        return "trả lời cuối"
    return node


def _result(state: dict) -> dict:
    return {
        "goal": state.get("goal", ""),
        "intent": state.get("intent", "general_qa"),
        "answer": state.get("answer", ""),
        "tool_trace": state.get("tool_trace", []),
        "observations": state.get("observations", []),
        "pending_approval": state.get("pending_approval"),
        "tokens": state.get("tokens", {}),
        "retries": state.get("retries", 0),
    }
