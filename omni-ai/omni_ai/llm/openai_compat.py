"""OPENAI-COMPATIBLE PROVIDER — implementation dùng chung.

OpenAI API và Gemini (OpenAI-compat endpoint) có giao thức giống hệt nhau →
một implementation, hai subclass chỉ khác (base_url, api_key, model).
Đây chính là lý do chọn kiến trúc này: thêm provider mới ≤ 10 dòng.

Timeout + 1 retry cho lỗi tạm thời (yêu cầu mục 6: timeout/retry) —
retry chỉ áp dụng cho lỗi network/5xx, KHÔNG retry 4xx (sai key sai mã, retry vô nghĩa).
"""
import asyncio
import json
import logging
from typing import Any, AsyncIterator

import httpx

from ..core.config import settings
from ..core.exceptions import LLMError

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(60.0)
# Lỗi tạm thời đáng retry: sự cố mạng/transport. Lỗi 5xx HTTP retry riêng trong _post_with_retry.
_RETRIABLE = (httpx.TransportError,)


class OpenAICompatProvider:
    name = "openai-compat"

    def __init__(self, base_url: str, api_key: str, model: str, embed_model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.embed_model = embed_model

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise LLMError(f"Provider {self.name}: chưa cấu hình API key")
        return {"Authorization": f"Bearer {self.api_key}"}

    async def _post_with_retry(self, url: str, payload: dict) -> dict:
        last_error: Exception | None = None
        for attempt in (1, 2):  # 1 retry — đủ cho lỗi spike
            try:
                async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                    response = await client.post(url, headers=self._headers(), json=payload)
                    response.raise_for_status()
                    return response.json()
            except _RETRIABLE as e:
                last_error = e
                logger.warning("[LLM %s] lần %d lỗi tạm thời (%s) — thử lại", self.name, attempt, e)
                await asyncio.sleep(1.5 * attempt)
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500 and attempt == 1:
                    # 5xx = lỗi phía provider, tạm thời → retry 1 lần
                    last_error = e
                    logger.warning("[LLM %s] lần %d provider 5xx — thử lại", self.name, attempt)
                    await asyncio.sleep(1.5)
                    continue
                # 4xx = lỗi của ta (key/model sai) — không retry, fail ngay kèm chi tiết
                raise LLMError(
                    f"Provider {self.name} trả {e.response.status_code}: {e.response.text[:300]}"
                ) from e
        raise LLMError(f"Provider {self.name} lỗi sau retry: {last_error}") from last_error

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.2,
    ) -> tuple[dict[str, Any], dict[str, int] | None]:
        payload: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": temperature}
        if tools:
            payload["tools"] = tools
        data = await self._post_with_retry(f"{self.base_url}/chat/completions", payload)
        message = data["choices"][0]["message"]
        usage = data.get("usage")
        return message, usage

    async def stream(self, messages: list[dict[str, Any]], temperature: float = 0.2) -> AsyncIterator[str]:
        """Streaming SSE — yield từng delta chữ. Usage trong stream không chuẩn hoá
        giữa các provider → không track ở chế độ stream (track ở chat())."""
        payload = {"model": self.model, "messages": messages, "temperature": temperature, "stream": True}
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                async with client.stream(
                    "POST", f"{self.base_url}/chat/completions",
                    headers=self._headers(), json=payload,
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        payload_data = line.removeprefix("data: ")
                        if payload_data == "[DONE]":
                            break
                        try:
                            delta = json.loads(payload_data)["choices"][0]["delta"].get("content")
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
                        if delta:
                            yield delta
        except httpx.HTTPError as e:
            raise LLMError(f"Streaming {self.name} thất bại: {e}") from e

    async def embed(self, texts: list[str]) -> tuple[list[list[float]], dict[str, int] | None]:
        data = await self._post_with_retry(
            f"{self.base_url}/embeddings",
            {"model": self.embed_model, "input": texts},
        )
        ordered = sorted(data["data"], key=lambda d: d["index"])
        return [item["embedding"] for item in ordered], data.get("usage")
