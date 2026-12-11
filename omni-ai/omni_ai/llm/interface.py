"""LLM PROVIDER INTERFACE — hợp đồng mà mọi adapter phải tuân theo.

Vì sao có interface này (yêu cầu cứng Dự-án-OmniAI.md: "không phụ thuộc cứng
vào một LLM provider")? Toàn bộ app chỉ biết Protocol này; adapter nào
(OpenAI/Gemini/mock) cũng "cắm" vào được → đổi provider = đổi 1 dòng env.

Mọi method trả (kết_quả, usage) — usage là dict token của provider trả về
(prompt/completion/total_tokens) → nguồn số liệu cho cost tracking.
"""
from typing import Any, AsyncIterator, Protocol, runtime_checkable


@runtime_checkable
class LLMProvider(Protocol):
    name: str

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.2,
    ) -> tuple[dict[str, Any], dict[str, int] | None]:
        """Gọi chat completions → (message, usage).
        tools != None → message có thể chứa "tool_calls" (function calling)."""
        ...

    def stream(
        self, messages: list[dict[str, Any]], temperature: float = 0.2
    ) -> AsyncIterator[str]:
        """Streaming — yield từng miếng chữ delta."""
        ...

    async def embed(self, texts: list[str]) -> tuple[list[list[float]], dict[str, int] | None]:
        """Văn bản → vector (RAG G5). Trả (vectors, usage)."""
        ...
