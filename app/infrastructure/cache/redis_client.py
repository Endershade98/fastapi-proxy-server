import json
from datetime import datetime
from collections.abc import Awaitable
from typing import Any, cast

import redis.asyncio as redis

from app.application.caching.models import CacheEntry
from app.config.settings import settings


class RedisClient:

    _INCREMENT_WITH_EXPIRY = """
    local count = redis.call('INCR', KEYS[1])

    if redis.call('TTL', KEYS[1]) == -1 then
        redis.call('EXPIRE', KEYS[1], ARGV[1])
    end

    return count
    """

    def __init__(self) -> None:
        self.redis = redis.from_url(settings.REDIS_URL)

    async def get(self, key: str) -> CacheEntry[Any] | None:
        raw = await self.redis.get(key)

        if raw is None:
            return None

        try:
            data = json.loads(raw)

            return CacheEntry(
                key=key,
                value=data["value"],
                ttl_seconds=data["ttl"],
                created_at=datetime.fromisoformat(
                    data["created_at"]
                ),
            )

        except (KeyError, ValueError, TypeError):
            return None

    async def get_ttl(self, key: str) -> int | None:
        ttl = await self.redis.ttl(key)
        return ttl if ttl >= 0 else None

    async def set(self, entry: CacheEntry[Any]) -> None:
        payload = {
            "value": entry.value,
            "ttl": entry.ttl_seconds,
            "created_at": entry.created_at.isoformat(),
        }

        await self.redis.set(
            entry.key,
            json.dumps(payload),
            ex=entry.ttl_seconds,
        )

    async def increment_with_expiry(
        self,
        key: str,
        window_seconds: int,
    ) -> int:

        if not isinstance(key, str) or not key.strip():
            raise ValueError("key is required")

        if (
            not isinstance(window_seconds, int)
            or isinstance(window_seconds, bool)
            or window_seconds <= 0
        ):
            raise ValueError(
                "window_seconds must be a positive integer"
            )

        operation = cast(
            Awaitable[object],
            self.redis.eval(
                self._INCREMENT_WITH_EXPIRY,
                1,
                key,
                window_seconds,
            ),
        )

        result = await operation

        if (
            not isinstance(result, int)
            or isinstance(result, bool)
        ):
            raise TypeError(
                "Redis returned an invalid counter"
            )

        return result

    async def incr(self, key: str) -> int:
        return await self.redis.incr(key)

    async def expire(self, key: str, seconds: int) -> None:
        await self.redis.expire(key, seconds)

    async def delete(self, key: str) -> None:
        await self.redis.delete(key)

    async def close(self) -> None:
        await self.redis.aclose()