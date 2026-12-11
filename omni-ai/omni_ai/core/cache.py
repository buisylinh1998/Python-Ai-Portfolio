"""Redis cache — cache-aside + rate limit (port ai-shop, nguyên văn thiết kế)."""
import json
import logging

import redis as redis_lib

from .config import settings

logger = logging.getLogger(__name__)

_client = redis_lib.Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


def get_json(key: str):
    try:
        raw = _client.get(key)
        return json.loads(raw) if raw else None
    except (redis_lib.RedisError, ValueError) as e:
        logger.warning("Redis GET lỗi (coi như cache miss): %s", e)
        return None


def set_json(key: str, value, ttl_seconds: int = 300) -> None:
    try:
        _client.set(key, json.dumps(value, ensure_ascii=False, default=str), ex=ttl_seconds)
    except (redis_lib.RedisError, TypeError, ValueError) as e:
        logger.warning("Redis SET lỗi (bỏ qua): %s", e)


def delete_prefix(prefix: str) -> None:
    try:
        keys = _client.keys(f"{prefix}*")
        if keys:
            _client.delete(*keys)
    except redis_lib.RedisError as e:
        logger.warning("Redis DELETE lỗi (bỏ qua): %s", e)
