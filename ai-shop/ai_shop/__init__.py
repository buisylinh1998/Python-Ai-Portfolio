"""AI Shop — E-commerce Backend + AI Business Assistant.

Project tổng hợp theo lộ trình 8 tuần (Lộ-trình.md):
    Tuần 1-2  Python + FastAPI       → api/, schemas/
    Tuần 3    Database + Backend     → models/, repositories/, core/database, Redis cache
    Tuần 4    Testing + Production   → tests/, Docker, CI (.github/workflows)
    Tuần 5    LLM Application        → core/llm.py, api/ai.py (chat + streaming)
    Tuần 6    RAG                    → services/rag_service.py, core/vector.py (Qdrant)
    Tuần 7    Agent                  → services/agent_service.py (tool-calling loop)

Kiến trúc 6 tầng (giống expense-tracker — đã kiểm chứng):
    api → service → repository → model → MySQL
    + core/cache.py  (Redis: cache-aside)
    + core/vector.py (Qdrant: embeddings)
    + core/llm.py    (LLM API: chat/embed/stream)
"""
__version__ = "1.0.0"
