"""Qdrant — vector DB cho RAG (port từ ai-shop, thêm LỌC THEO USER).

Mỗi user chỉ retrieval trong tài liệu của mình — Filter user_id ở mức Qdrant,
không phải lọc sau khi search (đúng kiểu authorization ở tầng storage).
"""
import logging
import uuid

from .config import settings
from .exceptions import ExternalServiceError

logger = logging.getLogger(__name__)

COLLECTION = "omni_documents"
# EMBED_DIM đọc từ settings.vector_dim (khớp model embed; đổi model = đổi số này + xoá collection)

_client = None


def get_client():
    global _client
    if _client is None:
        from qdrant_client import QdrantClient
        _client = QdrantClient(url=settings.qdrant_url, timeout=5)
    return _client


def ensure_collection() -> None:
    from qdrant_client.models import Distance, VectorParams
    try:
        client = get_client()
        if not client.collection_exists(COLLECTION):
            client.create_collection(
                COLLECTION,
                vectors_config=VectorParams(size=settings.vector_dim, distance=Distance.COSINE),
            )
    except Exception as e:
        raise ExternalServiceError(f"Qdrant lỗi: {e}") from e


def upsert_chunks(chunks: list[dict], vectors: list[list[float]]) -> int:
    """chunks: [{doc_id, user_id, title, chunk_index, text, page}] — payload đi kèm vector."""
    from qdrant_client.models import PointStruct
    try:
        ensure_collection()
        points = [
            PointStruct(id=str(uuid.uuid4()), vector=vector, payload=chunk)
            for chunk, vector in zip(chunks, vectors)
        ]
        get_client().upsert(COLLECTION, points=points, wait=True)
        return len(points)
    except ExternalServiceError:
        raise
    except Exception as e:
        raise ExternalServiceError(f"Qdrant upsert lỗi: {e}") from e


def search(vector: list[float], limit: int, user_id: int) -> list[dict]:
    """Semantic search + LỌC user_id ở mức Qdrant (authorization tầng storage)."""
    from qdrant_client.models import FieldCondition, Filter, MatchValue
    try:
        hits = get_client().query_points(
            COLLECTION,
            query=vector,
            limit=limit,
            query_filter=Filter(must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]),
        ).points
    except Exception as e:
        raise ExternalServiceError(f"Qdrant search lỗi: {e}") from e
    return [{**dict(h.payload or {}), "score": round(float(h.score), 3)} for h in hits]


def delete_by_doc(doc_id: int, user_id: int) -> None:
    from qdrant_client.models import FieldCondition, Filter, MatchValue
    try:
        get_client().delete(
            COLLECTION,
            points_selector=Filter(must=[
                FieldCondition(key="doc_id", match=MatchValue(value=doc_id)),
                FieldCondition(key="user_id", match=MatchValue(value=user_id)),
            ]),
        )
    except Exception as e:
        logger.warning("Qdrant delete lỗi (bỏ qua — keyword fallback vẫn hoạt động): %s", e)
