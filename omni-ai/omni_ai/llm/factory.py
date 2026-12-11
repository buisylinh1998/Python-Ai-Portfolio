"""LLM FACTORY — chọn provider theo settings (một dòng env đổi cả hệ).

Ưu tiên: provider được chọn mà thiếu key → MockProvider (nếu cho phép) —
đúng mock/test mode của prompt. Production: LLM_ALLOW_MOCK=false → 503.
"""
import logging

from ..core.config import settings
from ..core.exceptions import LLMError
from .gemini import GeminiProvider
from .interface import LLMProvider
from .mock import MockProvider
from .openai import OpenAIProvider

logger = logging.getLogger(__name__)

PROVIDERS = {
    "gemini": lambda: GeminiProvider(
        base_url=settings.gemini_base_url,
        api_key=settings.gemini_api_key,
        model=settings.llm_model,
        embed_model=settings.llm_embed_model,
    ),
    "openai": lambda: OpenAIProvider(
        base_url=settings.openai_base_url,
        api_key=settings.openai_api_key,
        model=settings.llm_model,
        embed_model=settings.llm_embed_model,
    ),
}

_KEY_FIELDS = {"gemini": "gemini_api_key", "openai": "openai_api_key"}


def get_provider() -> LLMProvider:
    provider_name = settings.llm_provider.lower().strip()
    if provider_name not in PROVIDERS:
        raise LLMError(f"LLM_PROVIDER '{provider_name}' không hỗ trợ. Chọn: {', '.join(PROVIDERS)}")

    key = getattr(settings, _KEY_FIELDS[provider_name], "")
    if not key:
        if settings.llm_allow_mock:
            logger.warning("[LLM] Provider %s thiếu API key → dùng MOCK provider (llm_allow_mock=True)", provider_name)
            return MockProvider()
        raise LLMError(f"Provider {provider_name} chưa cấu hình API key (LLM_ALLOW_MOCK=false)")
    return PROVIDERS[provider_name]()
