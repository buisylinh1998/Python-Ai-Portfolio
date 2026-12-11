"""DOCUMENT PARSERS (G5) — PDF/DOCX/CSV/XLSX/TXT/MD → danh sách trang văn bản.

Mỗi phần tử: {"text": str, "page": int|None}. PDF trả theo trang (citation
'số trang' mà prompt yêu cầu); DOCX/CSV không có khái niệm trang → None.
OCR (PaddleOCR) — DEFER theo prompt ("khi cần thiết"): ảnh upload hiện trả
lỗi rõ ràng hướng dẫn, không âm thầm trả rỗng.
"""
import io

from ..core.exceptions import ValidationError

SUPPORTED_EXTENSIONS = ("pdf", "docx", "csv", "xlsx", "xls", "txt", "md")


def parse_document(filename: str, data: bytes) -> list[dict]:
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        return _parse_pdf(data)
    if ext == "docx":
        return _parse_docx(data)
    if ext in ("csv", "xlsx", "xls"):
        return _parse_tabular(filename, data)
    if ext in ("txt", "md"):
        text = data.decode("utf-8", errors="replace")
        return [{"text": text, "page": None}] if text.strip() else []
    raise ValidationError(
        f"Định dạng .{ext} chưa hỗ trợ. Hỗ trợ: {', '.join(SUPPORTED_EXTENSIONS)}. "
        "Ảnh/OCR sẽ được bổ sung trong giai đoạn sau."
    )


def _parse_pdf(data: bytes) -> list[dict]:
    import fitz  # PyMuPDF
    pages = []
    with fitz.open(stream=data, filetype="pdf") as pdf:
        for i, page in enumerate(pdf, start=1):
            text = page.get_text().strip()
            if text:
                pages.append({"text": text, "page": i})
    return pages


def _parse_docx(data: bytes) -> list[dict]:
    import docx
    document = docx.Document(io.BytesIO(data))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return [{"text": "\n".join(paragraphs), "page": None}] if paragraphs else []


def _parse_tabular(filename: str, data: bytes) -> list[dict]:
    import pandas as pd
    if filename.lower().endswith(".csv"):
        df = pd.read_csv(io.BytesIO(data))
    else:
        df = pd.read_excel(io.BytesIO(data))
    preview = df.head(200).to_csv(index=False)   # giới hạn — tập lớn nên chunk theo phần
    return [{"text": f"Bảng {len(df)} dòng × {len(df.columns)} cột:\n{preview}", "page": None}]
