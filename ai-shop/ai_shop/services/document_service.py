"""RAG service — AI trả lời trên TÀI LIỆU NỘI BỘ (tuần 6).

RAG = Retrieval-Augmented Generation: "Lấy tài liệu liên quan TRƯỚC,
rồi mới cho LLM diễn giải dựa trên tài liệu đó" — nhờ vậy AI không bịa
về chính sách của shop mình.

FLOW INGEST (thêm tài liệu — POST /documents hoặc seed.py):
    content ──► CHUNK: cắt thành đoạn ~500 ký tự tại chỗ ngắt câu
            ──► EMBED: mỗi đoạn → vector (LLM API)     ← cần LLM_API_KEY
            ──► INDEX: upsert (vector + payload) vào Qdrant
    + lưu bản GỐC vào MySQL (nguồn sự thật, không phụ thuộc Qdrant)

FLOW QUERY (search — POST /ai/search-docs hoặc tool search_docs):
    câu hỏi ──► embed ──► Qdrant search top_k ──► các đoạn gần nghĩa nhất
    ──► trả kèm title = CITATION (nguồn trích dẫn)

KHÔNG CÓ KEY → MODE FALLBACK: quét từ khoá trong MySQL (LIKE từng từ)
— đúng luồng, kém thông minh hơn, nhưng demo được không cần tiền.
"""
from __future__ import annotations  # annotation lười — tránh trap method che builtin

from ..core import llm
from ..core import vector
from ..core.config import settings
from ..repositories import DocumentRepository


CHUNK_SIZE = 500   # ký tự/đoạn — quá lớn: noisy + tốn token; quá nhỏ: mất ngữ cảnh


def chunk_text(text: str) -> list[str]:
    """Cắt văn bản thành các đoạn ~CHUNK_SIZE, ưu tiên ngắt tại xuống dòng.
    Vì sao chunk? Trả cả tài liệu dài = tín hiệu loãng; đoạn nhỏ → retrieval chính xác."""
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > CHUNK_SIZE and current:
            chunks.append(current.strip())
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


class DocumentService:
    def __init__(self, db) -> None:
        self.docs = DocumentRepository(db)

    async def add(self, title: str, content: str, source: str = "internal") -> dict:
        """Ingest trọn vẹn — trả thông tin đã chunk/index bao nhiêu."""
        doc = self.docs.create(title, content, source)

        chunks = chunk_text(content)
        indexed = 0
        if settings.llm_api_key:
            vectors = await llm.embed(chunks)            # mỗi đoạn → vector
            payloads = [
                {"doc_id": doc.id, "title": title, "chunk_index": i, "text": chunk}
                for i, chunk in enumerate(chunks)
            ]
            indexed = vector.upsert_chunks(payloads, vectors)   # ghi Qdrant
        return {"id": doc.id, "title": title, "chunks": len(chunks), "indexed": indexed}

    async def search(self, query: str, limit: int = 4) -> dict:
        """Retrieval — tự chọn mode theo việc có key hay không."""
        if settings.llm_api_key:
            try:
                query_vector = (await llm.embed([query]))[0]
                hits = vector.search(query_vector, limit=limit)
                return {
                    "query": query,
                    "mode": "semantic (qdrant)",
                    "items": [
                        {"title": h.get("title", ""), "text": h.get("text", ""), "score": h["score"]}
                        for h in hits
                    ],
                }
            except Exception:
                pass  # Qdrant/LLM trục trặc → rơi xuống keyword (tính sẵn sàng > hoàn hảo)

        return self._keyword_search(query, limit)

    def _keyword_search(self, query: str, limit: int) -> dict:
        """FALLBACK: tách từ khoá, quét LIKE trong MySQL — không cần API nào.

        Dùng logic OR (tài liệu khớp BẤT KỲ từ nào đều được nhận, khớp nhiều
        từ hơn = điểm cao hơn) — nếu dùng AND thì câu hỏi dài gần như không
        bao giờ khớp vì 1 từ lạc nào đó sẽ kill toàn bộ kết quả."""
        words = [w for w in query.split() if len(w) >= 3][:6]
        match_count: dict[int, int] = {}
        docs_by_id: dict[int, object] = {}
        for word in words:
            for doc in self.docs.search_keyword([word], limit=20):
                docs_by_id[doc.id] = doc
                match_count[doc.id] = match_count.get(doc.id, 0) + 1

        ranked = sorted(docs_by_id.values(), key=lambda d: -match_count[d.id])[:limit]
        return {
            "query": query,
            "mode": "keyword (fallback)",
            "items": [
                {
                    "title": d.title,
                    "text": d.content[:300],
                    "score": round(match_count[d.id] / len(words), 2) if words else 0.0,
                }
                for d in ranked
            ],
        }
