"""LLM client dùng chung (tuần 5) — CHAT + EMBEDDINGS + STREAMING.

Một client cho cả 3 tính năng AI của project:
    agent_service   → chat(messages, tools=...)      (function calling)
    rag_service     → embed(texts)                    (vector cho Qdrant)
    api/ai.py       → chat_stream(messages)           (SSE realtime)

Tương thích mọi nhà cung cấp có API dạng OpenAI:
    OpenAI / OpenRouter / Gemini-OpenAI-compat — chỉ đổi LLM_BASE_URL.
ASYNC: dùng httpx.AsyncClient vì LLM trả lời mất 1-30s — nếu chạy sync
sẽ giữ 1 worker bịn rịn suốt; async nhả worker ra phục vụ request khác
(đây chính là bài Async/Await tuần 2 áp vào thực chiến).

Không có LLM_API_KEY → caller (service) tự rẽ nhánh fallback, KHÔNG gọi file này.
"""
from collections.abc import AsyncIterator
from typing import Any

import httpx

from .config import settings
from ..exceptions import LLMError

_TIMEOUT = httpx.Timeout(60.0)  # LLM trả lời chậm hơn API thường — cho 60s


def _headers() -> dict[str, str]:
    if not settings.llm_api_key:
        raise LLMError("Chưa cấu hình LLM_API_KEY trong .env")
    return {"Authorization": f"Bearer {settings.llm_api_key}"}


async def chat(messages: list[dict], tools: list[dict] | None = None, temperature: float = 0.2) -> tuple[dict, dict | None]:
    """Gọi /chat/completions → trả (message_của_assistant, usage_token).

    usage = {"prompt_tokens": …, "completion_tokens": …, "total_tokens": …}
    — provider trả kèm MỌI response; đây là nguồn số liệu cho cost tracking
    (checklist bổ sung: đếm xem mỗi câu hỏi tốn bao nhiêu token/tiền).
    tools != None → bật FUNCTION CALLING: message có thể chứa "tool_calls".
    """
    body: dict[str, Any] = {"model": settings.llm_model, "messages": messages, "temperature": temperature}
    if tools:
        body["tools"] = tools

    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.post(
                f"{settings.llm_base_url}/chat/completions",
                headers=_headers(),
                json=body,
            )
            response.raise_for_status()
            data = response.json()
            message = data["choices"][0]["message"]
            usage = data.get("usage")   # provider nào cũng trả; không có → None
            return message, usage
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
        raise LLMError(f"Gọi LLM thất bại: {e}") from e


async def chat_stream(messages: list[dict]) -> AsyncIterator[str]:
    """Streaming (tuần 5): LLM trả lời TỪNG MIẾNG thay vì chờ cả câu.

    stream=True → provider gửi SSE ("data: {...}") liên tục; ta bóc phần
    chữ trong từng miếng và yield tiếp — caller (api/ai.py) ghép thành
    SSE trả về browser, user thấy chữ chạy ra dần như ChatGPT.
    """
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            async with client.stream(
                "POST",
                f"{settings.llm_base_url}/chat/completions",
                headers=_headers(),
                json={
                    "model": settings.llm_model,
                    "messages": messages,
                    "temperature": 0.2,
                    "stream": True,  # ← chỗ biến streaming bật/tắt
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    payload = line.removeprefix("data: ")
                    if payload == "[DONE]":
                        break
                    delta = parse_delta(payload)
                    if delta:
                        yield delta
    except (httpx.HTTPError, KeyError, ValueError) as e:
        raise LLMError(f"Streaming LLM thất bại: {e}") from e


def parse_delta(sse_payload: str) -> str:
    """Bóc chữ từ 1 miếng SSE của provider: {"choices":[{"delta":{"content":"xin"}}]}"""
    import json
    data = json.loads(sse_payload)
    return data["choices"][0]["delta"].get("content") or ""


async def embed(texts: list[str]) -> list[list[float]]:
    """Văn bản → vector (tuần 6, Embeddings). Vector = toạ độ 'ý nghĩa':
    2 câu cùng nghĩa có vector gần nhau dù không trùng chữ."""
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.post(
                f"{settings.llm_base_url}/embeddings",
                headers=_headers(),
                json={"model": settings.llm_embed_model, "input": texts},
            )
            response.raise_for_status()
            data = response.json()["data"]
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
        raise LLMError(f"Gọi embeddings thất bại: {e}") from e
    # sắp theo index để đảm bảo đúng thứ tự với texts đầu vào
    return [item["embedding"] for item in sorted(data, key=lambda d: d["index"])]
