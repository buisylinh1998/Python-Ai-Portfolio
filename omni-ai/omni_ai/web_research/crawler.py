"""CRAWLER (G4) — tải URL công khai + trích text chính (title, đoạn văn).

Guardrail tái sử dụng: SSRF blocklist + giới hạn dung lượng (integrations.base).
Playwright chỉ thêm khi gặp trang cần render JS — hiện Crawler4Lean này đủ cho
trang tĩnh (đa số bài viết/tài liệu) — ghi rõ hạn chế trong README.
"""
import logging
from html.parser import HTMLParser

import httpx

from ..integrations.base import _assert_public_url

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(20.0)
_MAX_BYTES = 300_000
_SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}


class _TextExtractor(HTMLParser):
    """Trích title + text hiển thị từ HTML bằng stdlib (không thêm dependency)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        elif tag in _SKIP_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title = data.strip()
        elif self._skip_depth == 0:
            text = " ".join(data.split())
            if text:
                self._chunks.append(text)

    @property
    def text(self) -> str:
        return "\n".join(self._chunks)[:8000]


async def fetch_and_extract(url: str) -> dict:
    """Tải trang → {url, title, text}. Chặn SSRF + giới hạn 300KB."""
    _assert_public_url(url)
    async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
        response = await client.get(url, headers={"User-Agent": "OmniAI-Research/0.1"})
        response.raise_for_status()
        html = response.text[:_MAX_BYTES]

    extractor = _TextExtractor()
    extractor.feed(html)
    text = extractor.text
    if len(text) < 80:
        logger.warning("[Crawler] %s: nội dung text quá ngắn (có thể là trang JS-render) — cần Playwright", url)
    return {"url": url, "title": extractor.title or url, "text": text}
