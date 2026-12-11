"""AGENT STATE (G7) — trạng thái di chuyển qua các node của LangGraph.

LangGraph = đồ thị: mỗi NODE nhận state → trả state mới → EDGE quyết định đi đâu.
State là TypedDict: node trả về CHỈ CÁC FIELD MUỐN CẬP NHẬT (merge mặc định).
"""
from typing import TypedDict


class AgentState(TypedDict, total=False):
    goal: str                        # mục tiêu người dùng
    intent: str                      # intent đã detect (G3)
    plan: list[dict]                 # kế hoạch: [{"tool": "calculator"|None, "args": {}, "reason": "..."}]
    step_index: int                  # đang thực thi bước mấy
    observations: list[str]          # kết quả thu thập được (JSON string từng observation)
    tool_trace: list[dict]           # dấu vết tool đã chạy (trả về client minh bạch)
    answer: str                      # câu trả lời cuối (set bởi execute-trực-tiếp hoặc respond)
    pending_approval: dict | None    # phiếu chờ duyệt — agent DỪNG chờ con người
    tokens: dict                     # cost tracking cộng dồn
    retries: int                     # số lần reflect đã yêu cầu re-plan
    needs_replan: bool               # reflect đánh giá chưa đủ → re-plan
