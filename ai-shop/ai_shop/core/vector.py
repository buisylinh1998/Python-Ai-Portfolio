"""Qdrant — vector database (tuần 6).

So với expense-tracker (numpy so cosine trong bộ nhớ): Qdrant là vector DB
thật — lưu hàng triệu vector, index HNSW tra cứu nhanh, bền qua restart.

FLOW GHI (ingest — do rag_service gọi khi thêm tài liệu):
    chunk text → embed → upsert(Collection "shop_documents",
                               id, vector, payload{doc_id, title, chunk, index})

FLOW ĐỌC (retrieval):
    câu hỏi → embed → search() → top_k chunk GẦN NGHĨA NHẤT (kèm score)

Không có LLM_API_KEY → không tạo được vector → rag_service tự rẽ nhánh
keyword search, file này không bị gọi.
"""
import logging
import uuid

from .config import settings
from ..exceptions import ExternalServiceError

logger = logging.getLogger(__name__)

COLLECTION = "shop_documents"
# Chiều vector PHẢI khớp model embedding đang dùng:
#   text-embedding-004 (Gemini)      = 768   ← đang cấu hình trong .env
#   text-embedding-3-small (OpenAI)  = 1536  ← nếu đổi sang OpenAI thì sửa lại 1536
# và xoá collection cũ trong Qdrant dashboard (localhost:6333/dashboard) trước khi re-index.
EMBED_DIM = 768

_client = None  # lazy — chỉ nối Qdrant khi thực sự dùng (test không cần nó)


def get_client():
    global _client
    if _client is None:
        from qdrant_client import QdrantClient
        _client = QdrantClient(url=settings.qdrant_url, timeout=5)
    return _client


def ensure_collection() -> None:
    """Tạo collection nếu chưa có (idempotent). Collection ≈ 'table' của vector DB."""
    from qdrant_client.models import Distance, VectorParams
    try:
        client = get_client()
        if not client.collection_exists(COLLECTION):
            client.create_collection(
                COLLECTION,
                vectors_config=VectorParams(size=EMBED_DIM, distance=Distance.COSINE),
            )
    except Exception as e:  # qdrant_client raise nhiều loại lỗi → bọc chung
        raise ExternalServiceError(f"Qdrant lỗi: {e}") from e


def upsert_chunks(chunks: list[dict], vectors: list[list[float]]) -> int:
    """Ghi các chunk + vector vào Qdrant. Payload gắn theo vector là thứ
    retrieval trả về sau này (title để trích nguồn citation)."""
    from qdrant_client.models import PointStruct
    try:
        ensure_collection()
        points = [
            PointStruct(
                id=str(uuid.uuid4()),          # id point chỉ cần unique
                vector=vector,
                payload=chunk,                 # {doc_id, title, chunk_index, text}
            )
            for chunk, vector in zip(chunks, vectors)
        ]
        get_client().upsert(COLLECTION, points=points, wait=True)
        return len(points)
    except ExternalServiceError:
        raise
    except Exception as e:
        raise ExternalServiceError(f"Qdrant upsert lỗi: {e}") from e


def search(vector: list[float], limit: int = 4) -> list[dict]:
    """Tra top_k chunk gần nghĩa nhất → [{payload..., score}] — score càng cao càng liên quan."""
    try:
        hits = get_client().query_points(COLLECTION, query=vector, limit=limit).points
    except Exception as e:
        raise ExternalServiceError(f"Qdrant search lỗi: {e}") from e
    results = []
    for hit in hits:
        item = dict(hit.payload or {})
        item["score"] = round(float(hit.score), 3)
        results.append(item)
    return results
