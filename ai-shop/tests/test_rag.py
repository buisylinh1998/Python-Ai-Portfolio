"""Test RAG pipeline (mode fallback — không cần Qdrant/LLM key):
thêm tài liệu → tìm kiếm từ khoá → thấy đúng tài liệu + citation title."""
import pytest


@pytest.fixture
def doc(client, auth_headers):
    res = client.post("/documents", headers=auth_headers, json={
        "title": "Hướng dẫn vận chuyển",
        "content": (
            "Quy trình vận chuyển:\n"
            "1. Đơn nội thành giao trong 24 giờ.\n"
            "2. Đơn ngoại thành và tỉnh: 2-4 ngày làm việc.\n"
            "3. Miễn phí vận chuyển cho đơn từ 500.000đ."
        ),
    })
    assert res.status_code == 201
    return res.json()


def test_add_document_reports_chunks(client, auth_headers, doc):
    """add trả về số chunk đã cắt — không có key → indexed=0 (không lên Qdrant) nhưng chunks>0."""
    assert doc["chunks"] >= 1
    assert doc["indexed"] == 0    # không có LLM_API_KEY → chỉ lưu MySQL, chưa vector


def test_search_docs_keyword_fallback(client, auth_headers, doc):
    # query có dấu — keyword search là LIKE nên cần khớp ký tự trong nội dung gốc
    res = client.post("/ai/search-docs", json={"question": "Vận chuyển mất bao lâu?"}, headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["mode"].startswith("keyword")
    assert len(body["items"]) >= 1
    assert body["items"][0]["title"] == "Hướng dẫn vận chuyển"   # CITATION: title để trích nguồn


def test_search_docs_no_match(client, auth_headers, doc):
    res = client.post("/ai/search-docs", json={"question": "khong lien quan gi ca"}, headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["items"] == []      # không khớp từ khoá → trả rỗng, không bịa
