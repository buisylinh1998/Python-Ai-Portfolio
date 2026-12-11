"""G4+G5+G6 test — Web Research · RAG · Data Analysis (offline, mock mode)."""
import pytest


# ================= G4: WEB RESEARCH =================

def test_research_honest_without_tavily_key(client, admin_headers):
    """KHÔNG có TAVILY_API_KEY → trả mode=unavailable TRUNG THỰC, không bịa kết quả."""
    res = client.post("/research/search", json={"query": "tin mới nhất về AI"}, headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "unavailable"
    assert body["results"] == []
    assert "TAVILY_API_KEY" in body["notice"]


def test_crawler_extractor_parses_html():
    from omni_ai.web_research.crawler import _TextExtractor
    parser = _TextExtractor()
    parser.feed(
        "<html><head><title>Báo giá vàng</title></head><body>"
        "<script>var x = 'này phải bị bỏ';</script>"
        "<p>Giá vàng tăng 2%</p><p>USD ổn định</p></body></html>"
    )
    assert parser.title == "Báo giá vàng"
    assert "Giá vàng tăng 2%" in parser.text
    assert "này phải bị bỏ" not in parser.text       # script bị loại


# ================= G5: RAG =================

def test_upload_txt_and_keyword_ask(client, admin_headers):
    """Không key → indexed=0 (chưa lên Qdrant) NHƯNG keyword retrieval vẫn trả lời + citation."""
    files = {"file": ("chinh-sach.txt", b"He thong ho tro khach hang 24/7 qua email support@example.com", "text/plain")}
    res = client.post("/rag/documents/upload?title=Hỗ trợ", files=files, headers=admin_headers)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["chunks"] >= 1
    assert body["indexed"] == 0                       # không key → chỉ PG, chưa lên Qdrant

    res = client.post("/rag/ask", json={"question": "Ho tro khach hang bao lau?"}, headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["sources"], "phải có citation nguồn"
    assert body["sources"][0]["title"] == "Hỗ trợ"


def test_upload_unsupported_extension_400(client, admin_headers):
    files = {"file": ("virus.exe", b"MZ...", "application/octet-stream")}
    res = client.post("/rag/documents/upload", files=files, headers=admin_headers)
    assert res.status_code == 400
    assert "chưa hỗ trợ" in res.json()["detail"]


def test_document_isolation_and_delete(client, admin_headers, customer_headers):
    files = {"file": ("a.txt", b"Noi dung tai lieu rieng", "text/plain")}
    created = client.post("/rag/documents/upload", files=files, headers=admin_headers).json()
    doc_id = created["id"]

    # customer không thấy tài liệu của admin
    assert client.get("/rag/ask", headers=customer_headers).status_code in (405, 422)
    res = client.post("/rag/ask", json={"question": "tai lieu rieng"}, headers=customer_headers)
    assert res.json()["sources"] == []                # keyword không tìm thấy (khác user)

    assert client.delete(f"/rag/documents/{doc_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/rag/documents/{doc_id}", headers=admin_headers).status_code == 404


def test_pdf_upload_with_pages(client, admin_headers):
    """PDF thật (PyMuPDF) — citation phải kèm SỐ TRANG (yêu cầu prompt)."""
    import fitz
    pdf_bytes = fitz.open()                           # tạo PDF 1 trang trong bộ nhớ
    page = pdf_bytes.new_page()
    page.insert_text((72, 72), "Chinh sach bao hanh: 12 thang cho moi san pham.")
    data = pdf_bytes.tobytes()

    files = {"file": ("bao-hanh.pdf", data, "application/pdf")}
    res = client.post("/rag/documents/upload", files=files, headers=admin_headers)
    assert res.status_code == 201, res.text
    assert res.json()["pages"] == 1

    res = client.post("/rag/ask", json={"question": "bao hanh bao nhieu thang?"}, headers=admin_headers)
    body = res.json()
    assert body["sources"] and body["sources"][0]["page"] == 1    # citation có số trang


# ================= G6: DATA ANALYSIS =================

@pytest.fixture
def dataset(client, admin_headers):
    csv = "san_pham,doanh_thu\nA,100\nB,300\nC,200\nD,150\n"
    files = {"file": ("doanh-thu.csv", csv.encode(), "text/csv")}
    res = client.post("/data/upload", files=files, headers=admin_headers)
    assert res.status_code == 201, res.text
    return res.json()


def test_dataset_summary(client, admin_headers, dataset):
    res = client.get(f"/data/{dataset['id']}/summary", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["rows"] == 4
    assert set(body["columns"]) == {"san_pham", "doanh_thu"}


def test_groupby_agg_operation(client, admin_headers, dataset):
    res = client.post(
        f"/data/{dataset['id']}/analyze",
        json={"operation": "groupby_agg", "params": {"by": "san_pham", "column": "doanh_thu", "agg": "sum"}},
        headers=admin_headers,
    )
    results = {r["key"]: r["value"] for r in res.json()["result"]["results"]}
    assert results == {"A": 100.0, "B": 300.0, "C": 200.0, "D": 150.0}


def test_chart_plotly_json(client, admin_headers, dataset):
    res = client.post(
        f"/data/{dataset['id']}/chart",
        json={"kind": "bar", "labels_col": "san_pham", "values_col": "doanh_thu"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    spec = res.json()["plotly_json"]
    assert spec["data"][0]["type"] == "bar"


def test_unknown_operation_and_column_400(client, admin_headers, dataset):
    res = client.post(f"/data/{dataset['id']}/analyze",
                      json={"operation": "exec", "params": {}}, headers=admin_headers)
    assert res.status_code == 400                     # whitelist — không có 'exec' (an toàn)

    res = client.post(f"/data/{dataset['id']}/analyze",
                      json={"operation": "groupby_agg",
                            "params": {"by": "cot-lua", "column": "doanh_thu", "agg": "sum"}},
                      headers=admin_headers)
    assert res.status_code == 400                     # cột không tồn tại


def test_sort_values(client, admin_headers, dataset):
    res = client.post(
        f"/data/{dataset['id']}/analyze",
        json={"operation": "sort_values", "params": {"column": "doanh_thu", "ascending": False}},
        headers=admin_headers,
    )
    rows = res.json()["result"]["rows"]
    assert rows[0]["doanh_thu"] == 300                # giảm dần
