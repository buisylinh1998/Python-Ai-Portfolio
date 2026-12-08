"""Redis cache — CACHE-ASIDE PATTERN (tuần 3, Nhóm C: Caching).

FLOW ĐỌC (điểm đích của cache):
    request → get_json(key) ─┬─ HIT  → trả ngay, KHÔNG đụng MySQL (nhanh ~1ms)
                             └─ MISS → query MySQL → set_json(key, ttl) → trả
FLOW GHI (điều kiện bắt buộc để cache không ra dữ liệu stale):
    update/delete → XOÁ key liên quan (invalidate) → lần đọc sau tự nạp mới
    (chọn XOÁ thay vì CẬP NHẬT cache vì đơn giản và không có race-condition)

NGUYÊN TẮC SỐNG CÒN: Redis chỉ là TĂNG TỐC, không phải nguồn sự thật.
Mọi lỗi Redis (chết, timeout, full) đều NUỐT IM và coi như cache miss —
API phải chạy bình thường khi Redis không có. Vì vậy mọi hàm đều try/except.

Key naming convention: "shop:product:{id}", "shop:stats:revenue" — prefix
giúp delete_prefix("shop:") xoá sạch cache của shop khi cần.
"""
import json
import logging

import redis as redis_lib

from .config import settings

logger = logging.getLogger(__name__)

# decode_responses=True → nhận/trả str (không phải bytes) — đọc dễ hơn
_client = redis_lib.Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=2,  # Redis chết → lỗi sau 2s thay vì treo request
    socket_timeout=2,
)


def get_json(key: str):
    """Cache HIT → dict; MISS hoặc Redis chết → None (coi như miss)."""
    try:
        raw = _client.get(key)
        return json.loads(raw) if raw else None
    except (redis_lib.RedisError, ValueError) as e:
        logger.warning("Redis GET lỗi (coi như cache miss): %s", e)
        return None


def set_json(key: str, value, ttl_seconds: int = 300) -> None:
    """Lưu JSON với TTL (sống 5 phút mặc định — tầng phòng thủ thứ 2
    chống stale data nếu ai quên invalidate)."""
    try:
        _client.set(key, json.dumps(value, ensure_ascii=False, default=str), ex=ttl_seconds)
    except (redis_lib.RedisError, TypeError, ValueError) as e:
        logger.warning("Redis SET lỗi (bỏ qua): %s", e)


def delete_prefix(prefix: str) -> None:
    """Xoá mọi key có prefix — dùng khi dữ liệu nguồn đổi (invalidate)."""
    try:
        keys = _client.keys(f"{prefix}*")
        if keys:
            _client.delete(*keys)
    except redis_lib.RedisError as e:
        logger.warning("Redis DELETE lỗi (bỏ qua): %s", e)
