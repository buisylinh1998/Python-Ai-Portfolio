"""AGENT SERVICE — 'bộ não' trả lời câu hỏi kinh doanh (tuần 7).

Đây là trái tim AI của project, hiện thực hoá đúng 6 bước trong đề bài:
    1. Nhận yêu cầu        (api/ai.py → AgentService.ask)
    2. Phân tích yêu cầu   (LLM đọc câu hỏi, HOẶC fallback đo từ khoá)
    3. Chọn tool phù hợp   (function calling: LLM 'gọi' 1 trong 4 tool)
    4. Query DB / RAG      (TOOL_RUNNERS thực thi → số liệu MySQL / Qdrant)
    5. Tổng hợp kết quả    (kết quả tool gửi lại LLM → câu trả lời hoàn chỉnh)
    6. Trả lời kèm nguồn   (tool_trace + sources trong AgentAnswer)

VÒNG LẶP TOOL-CALLING (khi có LLM_API_KEY) — chính là node+edge của LangGraph
viết tay; tuần sau nâng lên LangGraph chỉ là đổi cách ĐIỀU PHỐI cùng vòng lặp:

    messages = [system, user_câu_hỏi]
    lặp tối đa MAX_STEPS=4:
        reply = LLM(messages, tools=TOOL_SCHEMAS)
        ├─ reply có tool_calls → thực thi từng tool bằng DỮ LIỆU THẬT
        │      → gắn kết quả vào messages (role="tool") → lặp tiếp
        └─ reply là CHỮ   → đó là câu trả lời cuối → thoát vòng lặp

NGUYÊN TẮC SỐ 1 (không thoả hiệp): SỐ LIỆU LUÔN TỪ MySQL/Qdrant.
LLM chỉ được phép: chọn tool + diễn giải số liệu có sẵn. System prompt
nhắc luật này — chống hallucination đúng yêu cầu đề bài.

KHÔNG CÓ KEY → FALLBACK ROUTER: đo ý định bằng từ khoá → chạy đúng 1 tool
→ dựng câu trả lời mẫu từ chính số liệu đó. Luồng minh bạch, không cần tiền.
"""

import json
import logging
import unicodedata

from ..core import llm
from ..core.config import settings
from .tools import AgentTools, TOOL_RUNNERS

logger = logging.getLogger(__name__)

MAX_STEPS = 4  # giới hạn vòng lặp — phòng LLM "xoay vòng" gọi tool vô hạn


def _deaccent(text: str) -> str:
    """'Sản phẩm BÁN CHẠY' → 'san pham ban chay' — so khớp từ khoá bất kể dấu."""
    no_marks = "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    )
    return no_marks.replace("đ", "d").replace("Đ", "D").lower()


SYSTEM_PROMPT = (
    "Bạn là trợ lý phân tích kinh doanh của một cửa hàng. QUY TẮC BẮT BUỘC:\n"
    "1. CHỈ dùng số liệu từ kết quả tool trả về — tuyệt đối không tự bịa số.\n"
    "2. Nếu câu hỏi cần số liệu mà chưa có tool result → hãy gọi tool phù hợp trước.\n"
    "3. Khi trích dẫn tài liệu nội bộ, ghi nguồn dạng [tài liệu: <title>].\n"
    "4. Trả lời ngắn gọn bằng tiếng Việt, tối đa 5 câu.\n"   # ⚠️ thiếu \n → các luật dính liền
    "5. Tên của bạn là Linh.\n"                               # (chuỗi Python kề nhau tự nối)
    "6. Chỉ trả lời những câu hỏi liên quan tới shop như sản phẩm, "
    "hỏi ngoài lề những vấn đề khác thì không trả lời."
)

# Prompt cho STREAMING chat (/ai/chat/stream): CÙNG nhân vật Linh nhưng KHÔNG có
# luật gọi tool — vì stream endpoint chạy chat thuần (không truyền tools).
# Nhét nguyên SYSTEM_PROMPT (có luật "phải gọi tool") vào chat không tool thì
# model sẽ trả lời kiểu "tôi cần gọi tool nhưng không thể" — rất khó chịu.
CHAT_SYSTEM_PROMPT = (
    "Bạn là Linh — trợ lý thân thiện của cửa hàng. Trả lời ngắn gọn bằng tiếng "
    "Việt, tối đa 5 câu.\n"
    "1. Chỉ trả lời các câu hỏi liên quan tới cửa hàng (sản phẩm, giá, tồn kho, "
    "chính sách, đơn hàng); câu ngoài lề thì lịch sự từ chối.\n"
    "2. Trong chế độ chat này bạn KHÔNG tra cứu được dữ liệu trực tiếp — nếu "
    "người dùng hỏi số liệu chính xác (doanh thu, tồn kho cụ thể), hãy trả lời "
    "chung chung và gợi ý họ dùng khung hỏi đáp phân tích của cửa hàng."
)

# Mô tả tool cho LLM — LLM ĐỌC phần "description" để quyết định khi nào gọi tool nào.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_sales_stats",
            "description": "Số liệu tổng hợp cửa hàng: doanh thu theo tháng, sản phẩm bán chạy, tồn kho thấp. Dùng cho câu hỏi về doanh thu/bán chạy.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_low_stock",
            "description": "Danh sách sản phẩm sắp hết hàng dưới ngưỡng. Dùng cho câu hỏi về tồn kho/kho.",
            "parameters": {
                "type": "object",
                "properties": {
                    "threshold": {
                        "type": "integer",
                        "description": "Ngưỡng tồn kho, mặc định 5",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Tìm sản phẩm theo từ khoá trong tên. Dùng cho câu hỏi về sản phẩm cụ thể/giá.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "Từ khoá tên sản phẩm"}
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Tìm kiếm trong tài liệu nội bộ (chính sách hoàn tiền, vận chuyển, đổi trả). Dùng cho câu hỏi về chính sách/quy trình.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Câu/triệu muốn tìm trong tài liệu",
                    }
                },
                "required": ["query"],
            },
        },
    },
]


class AgentService:
    def __init__(self, db) -> None:
        self.tools = AgentTools(db)

    # ================================================================
    # ĐIỂM VÀO — api/ai.py gọi duy nhất hàm này
    # ================================================================
    async def ask(self, question: str) -> dict:
        logger.debug("LLM API Key configured: %s", bool(settings.llm_api_key))
        if settings.llm_api_key:
            try:
                return await self._ask_with_llm(question)
            except Exception as e:
                logger.warning("Agent LLM lỗi (%s) → rơi về fallback", e)
        return await self._ask_fallback(question)

    # ================================================================
    # NHÁNH 1 — LLM điều phối (function calling loop)
    # ================================================================
    async def _ask_with_llm(self, question: str) -> dict:
        messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ]
        tool_trace: list[dict] = []
        sources: list[dict] = []

        for _ in range(MAX_STEPS):
            reply = await llm.chat(messages, tools=TOOL_SCHEMAS)

            tool_calls = reply.get("tool_calls")
            if not tool_calls:
                # —— LLM đã có đủ thông tin → trả lời bằng chữ: thoát ——
                return {
                    "answer": (reply.get("content") or "").strip(),
                    "tool_trace": tool_trace,
                    "sources": sources,
                }

            # —— LLM muốn chạy tool: thực thi bằng DỮ LIỆU THẬT ——
            messages.append(reply)  # giữ lại lượt "LLM yêu cầu gọi tool"
            for call in tool_calls:
                name = call["function"]["name"]
                args = json.loads(call["function"].get("arguments") or "{}")

                runner = TOOL_RUNNERS.get(name)
                result = (
                    await runner(self.tools, args)
                    if runner
                    else {"error": f"tool {name} không tồn tại"}
                )

                tool_trace.append({"tool": name, "args": args})
                if name == "search_docs":
                    for doc in result.get("documents", []):
                        sources.append({"type": "qdrant", "ref": doc.get("title", "")})
                else:
                    sources.append({"type": "mysql", "ref": name})

                # gửi KẾT QUẢ TOOL lại cho LLM — bước 5 'Tổng hợp kết quả'
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )

        return {
            "answer": "Xin lỗi, tôi cần nhiều bước hơn để trả lời câu hỏi này.",
            "tool_trace": tool_trace,
            "sources": sources,
        }

    # ================================================================
    # NHÁNH 2 — FALLBACK: đo ý định bằng từ khoá → chạy 1 tool → dựng câu
    # ================================================================
    async def _ask_fallback(self, question: str) -> dict:
        # BỎ DẤU tiếng Việt trước khi đo ý định: user gõ "ban chay" hay "bán chạy"
        # đều phải khớp cùng một nhóm từ khoá (đây là thực tế gõ tiếng Việt không dấu)
        q = _deaccent(question)
        tool_trace, sources = [], []

        async def run(tool_name: str, args: dict):
            tool_trace.append({"tool": tool_name, "args": args})
            sources.append(
                {
                    "type": "qdrant" if tool_name == "search_docs" else "mysql",
                    "ref": tool_name,
                }
            )
            return await TOOL_RUNNERS[tool_name](self.tools, args)

        # Thứ tự ưu tiên đo ý định — mỗi nhóm từ khoá ứng 1 tool
        if any(w in q for w in ("doanh thu", "revenue", "ban chay", "ban duoc", "top")):
            stats = await run("get_sales_stats", {})
            revenue = stats.get("revenue_by_month", [])
            top = stats.get("top_products", [])
            parts = []
            if revenue:
                latest = revenue[-1]
                parts.append(
                    f"Doanh thu tháng {latest['month']}: {latest['revenue']:,.0f}đ."
                )
                if len(revenue) >= 2:
                    prev = revenue[-2]
                    change = (
                        ((latest["revenue"] - prev["revenue"]) / prev["revenue"] * 100)
                        if prev["revenue"]
                        else 0
                    )
                    parts.append(
                        f"So với {prev['month']} {'tăng' if change >= 0 else 'giảm'} {abs(change):.0f}%."
                    )
            else:
                parts.append("Chưa có đơn hàng nào trong hệ thống.")
            if top:
                best = top[0]
                parts.append(
                    f"Sản phẩm bán chạy nhất là '{best['product']}' "
                    f"({best['quantity_sold']} chiếc, {best['revenue']:,.0f}đ)."
                )
            answer = " ".join(parts)

        elif any(w in q for w in ("het hang", "ton kho", "kho", "stock")):
            low = await run("get_low_stock", {"threshold": 5})
            products = low.get("products", [])
            if products:
                names = ", ".join(
                    f"{p['name']} (còn {p['stock']})" for p in products[:5]
                )
                answer = f"Sản phẩm sắp hết hàng (≤5): {names}."
            else:
                answer = "Tồn kho hiện ổn — không sản phẩm nào dưới ngưỡng 5."

        elif any(
            w in q
            for w in (
                "tai lieu",
                "chinh sach",
                "hoan tien",
                "doi tra",
                "van chuyen",
                "hoan",
            )
        ):
            docs = await run("search_docs", {"query": question})
            found = docs.get("documents", [])
            if found:
                # citation NGUỒN theo từng tài liệu — đề bài yêu cầu 'trả lời kèm nguồn'
                sources.extend({"type": "qdrant", "ref": d["title"]} for d in found)
                pieces = [
                    f"[tài liệu: {d['title']}] {d['text'][:200]}..." for d in found
                ]
                answer = "Theo tài liệu nội bộ: " + " | ".join(pieces)
            else:
                answer = "Không tìm thấy tài liệu nào khớp câu hỏi."

        else:
            # Tìm sản phẩm: thử TỪNG từ (≥3 ký tự) thay vì cả câu — vì LIKE cả câu
            # gần như không bao giờ khớp tên sản phẩm
            found = []
            for word in [w for w in q.replace("?", " ").split() if len(w) >= 3]:
                products = await run("search_products", {"keyword": word})
                found = products.get("products", [])
                if found:
                    break
            if found:
                listing = ", ".join(
                    f"{p['name']} ({p['price']:,.0f}đ)" for p in found[:5]
                )
                answer = f"Sản phẩm khớp: {listing}."
            else:
                answer = (
                    "Không tìm thấy kết quả. Bạn có thể hỏi về: doanh thu, sản phẩm bán chạy, "
                    "tồn kho, hoặc chính sách (hoàn tiền/đổi trả/vận chuyển)."
                )

        return {
            "answer": answer + " (fallback cục bộ — chưa cấu hình LLM_API_KEY)",
            "tool_trace": tool_trace,
            "sources": sources,
        }
