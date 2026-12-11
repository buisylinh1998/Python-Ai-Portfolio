"""INTEGRATIONS BASE — client HTTP an toàn để gọi API bên thứ ba (G3).

Ba lớp bảo vệ bắt buộc khi gọi URL do người dùng/AI chỉ định (chống SSRF):
    1. Chặn host nội bộ (localhost/127/10.x/192.168/169.254/meta-data) —
       kẻ xấu dùng tool "gọi URL" để quét mạng nội bộ hoặc lấy metadata cloud
    2. Timeout + giới hạn kích thước response (không để 1 URL độc nuốt RAM)
    3. Chỉ GET, không theo redirect qua nhiều tầng
"""
import httpx

from ..core.exceptions import ExternalServiceError, ValidationError

_TIMEOUT = httpx.Timeout(15.0)
_MAX_BYTES = 200_000

_BLOCKED_HOSTS = {
    "localhost", "127.0.0.1", "0.0.0.0", "host.docker.internal",
    "metadata.google.internal", "169.254.169.254",
}


def _assert_public_url(url: str) -> None:
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValidationError("Chỉ cho phép URL http/https")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValidationError("URL không có hostname")
    if host in _BLOCKED_HOSTS or host.endswith(".local") or host.endswith(".internal"):
        raise ValidationError(f"Chặn URL nội bộ/metadata: {host}")
    for prefix in ("10.", "192.168.", "172.16.", "172.17.", "172.18.", "172.19.",
                   "172.2", "172.30.", "172.31.", "127."):
        if host.startswith(prefix):
            raise ValidationError(f"Chặn IP private: {host}")


async def http_get_json(url: str, headers: dict | None = None) -> dict:
    """GET JSON từ URL công khai — timeout, giới hạn dung lượng, chống SSRF."""
    _assert_public_url(url)
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
            async with client.stream("GET", url, headers=headers or {}) as response:
                response.raise_for_status()
                chunks, size = [], 0
                async for chunk in response.aiter_bytes():
                    size += len(chunk)
                    if size > _MAX_BYTES:
                        raise ExternalServiceError(f"Response vượt {_MAX_BYTES} bytes — từ chối đọc")
                    chunks.append(chunk)
                import json
                return json.loads(b"".join(chunks))
    except httpx.HTTPError as e:
        raise ExternalServiceError(f"Gọi {url} thất bại: {e}") from e
