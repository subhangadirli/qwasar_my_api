"""Redis cache helper with graceful degradation.

If Redis is unreachable the API keeps working (cache becomes a no-op) so the
project runs out of the box without a Redis server for local development.
"""
import json
import logging
from typing import Any

import redis

from app.config import settings

logger = logging.getLogger(__name__)


class Cache:
    def __init__(self, url: str) -> None:
        try:
            self._client: redis.Redis | None = redis.from_url(url, decode_responses=True)
            self._client.ping()
            logger.info("Connected to Redis at %s", url)
        except (redis.RedisError, OSError) as exc:  # pragma: no cover - env dependent
            logger.warning("Redis unavailable (%s); running without cache.", exc)
            self._client = None

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def get(self, key: str) -> Any | None:
        if not self._client:
            return None
        try:
            raw = self._client.get(key)
            return json.loads(raw) if raw else None
        except (redis.RedisError, ValueError):
            return None

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        if not self._client:
            return
        try:
            self._client.set(key, json.dumps(value, default=str), ex=ttl or settings.cache_ttl_seconds)
        except redis.RedisError:
            pass

    def delete_pattern(self, pattern: str) -> None:
        """Invalidate every key matching a glob pattern (e.g. after a write)."""
        if not self._client:
            return
        try:
            for key in self._client.scan_iter(match=pattern):
                self._client.delete(key)
        except redis.RedisError:
            pass


cache = Cache(settings.redis_url)
