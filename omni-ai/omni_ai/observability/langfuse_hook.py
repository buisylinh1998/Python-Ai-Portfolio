"""LANGFUSE HOOK (G9) — trace agent run (item Log-trace nâng cấp lên production).

ĐIỀU KIỆN: LANGFUSE_PUBLIC_KEY + LANGFUSE_SECRET_KEY trong .env (Langfuse Cloud
hoặc self-host). Thiếu key → get_tracer() trả None → mọi gọi là no-op —
app KHÔNG BAO GIỜ lỗi vì observability (cùng triết lý với Redis cache).

Dùng: tracer = get_tracer()
      if tracer: trace = tracer.trace_agent(goal) ... trace.update(output=answer)
"""
import logging

logger = logging.getLogger(__name__)


def get_tracer():
    try:
        from ..core.config import settings
        if not (settings.langfuse_public_key and settings.langfuse_secret_key):
            return None
        from langfuse import Langfuse
        return Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
    except Exception as e:                     # noqa: BLE001 — thiếu package/key đều no-op
        logger.warning("[Langfuse] không khởi tạo được (%s) → observability no-op", e)
        return None


class _NoopTrace:
    def update(self, **kwargs):
        pass

    def span(self, **kwargs):
        return self


def trace_agent(goal: str):
    """Trả trace object (Langfuse) hoặc noop — caller không cần if/else."""
    tracer = get_tracer()
    if tracer is None:
        return _NoopTrace()
    try:
        return tracer.trace(name="agent-run", input={"goal": goal})
    except Exception as e:                     # noqa: BLE001
        logger.warning("[Langfuse] trace lỗi (no-op): %s", e)
        return _NoopTrace()
