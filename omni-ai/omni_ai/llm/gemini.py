"""Gemini adapter — 10 dòng vì Gemini có endpoint OpenAI-compatible."""
from .openai_compat import OpenAICompatProvider


class GeminiProvider(OpenAICompatProvider):
    name = "gemini"
