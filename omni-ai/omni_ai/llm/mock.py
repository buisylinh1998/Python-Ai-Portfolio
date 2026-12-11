"""MOCK PROVIDER — mock/test mode theo yêu cầu mục 6 của prompt:
"Nếu thiếu API Key hoặc dịch vụ bên ngoài, xây dựng integration hoàn chỉnh,
hỗ trợ cấu hình qua .env và có mock/test mode. Không giả lập kết quả thật
trong production."

→ Khi provider được chọn thiếu key: factory trả MockProvider (nếu
llm_allow_mock=True) — trả lời cố định + usage bằng 0 + phản hồi có gắn cờ
`mock: true` để client (UI/Postman) phân biệt rõ ràng, không ai nhầm là AI thật.
Set LLM_ALLOW_MOCK=false trong .env khi chạy production → thiếu key = lỗi 503.
"""
import hashlib
from typing import Any, AsyncIterator

from ..core.config import settings
from ..core.exceptions import LLMError


class MockProvider:
    name = "mock"
    last_messages: list[dict] = []   # test dùng để soi messages provider nhận được

    def __init__(self) -> None:
        if not settings.llm_allow_mock:
            raise LLMError(
                "Provider chưa cấu hình API key và LLM_ALLOW_MOCK=false → không cho phép mock."
            )

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.2,
    ) -> tuple[dict[str, Any], dict[str, int] | None]:
        MockProvider.last_messages = messages
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        content = (
            f"[MOCK] Tôi là OmniAI (provider mock — chưa cấu hình API key thật). "
            f"Tôi nhận được: '{str(last_user)[:120]}'. Điền GEMINI_API_KEY/OPENAI_API_KEY "
            f"trong .env để có câu trả lời AI thật. Kết quả tool nếu có sẽ nằm trong message role='tool'."
        )
        if tools:
            # mock vẫn "gọi" tool đầu tiên để pipeline function-calling test được offline
            first = tools[0]["function"]["name"] if tools else None
            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": "mock_call_1",
                    "type": "function",
                    "function": {"name": first, "arguments": "{}"},
                }],
                "mock": True,
            }, {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        return {"role": "assistant", "content": content, "mock": True}, {
            "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
        }

    async def stream(self, messages: list[dict[str, Any]], temperature: float = 0.2) -> AsyncIterator[str]:
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        reply = (
            f"[MOCK stream] Bạn hỏi: '{str(last_user)[:120]}'. "
            "Điền API key trong .env để có câu trả lời AI thật, stream từng chữ như này."
        )
        for word in reply.split(" "):
            yield word + " "

    async def embed(self, texts: list[str]) -> tuple[list[list[float]], dict[str, int] | None]:
        """Vector giả lập DỮ ĐỊNH từ hash — cùng text luôn cùng vector (RAG test ổn định)."""
        vectors = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            vector = [b / 255.0 for b in digest[:8]]  # 8 chiều mock
            vectors.append(vector)
        return vectors, {"prompt_tokens": sum(len(t) for t in texts), "completion_tokens": 0,
                         "total_tokens": sum(len(t) for t in texts)}
