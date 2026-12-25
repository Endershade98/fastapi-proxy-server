# app/infrastructure/cache/redis_client.py

import json
from datetime import datetime

import redis.asyncio as redis

from app.application.caching.models import CacheEntry
from app.config.settings import settings


class RedisClient:

    def __init__(self):
        self.redis = redis.from_url(settings.REDIS_URL)

    async def get(self, key: str) -> CacheEntry | None:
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

    async def set(self, entry: CacheEntry) -> None:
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

    async def incr(self, key: str) -> int:
        return await self.redis.incr(key)

    async def expire(self, key: str, seconds: int) -> None:
        await self.redis.expire(key, seconds)

    async def delete(self, key: str) -> None:
        await self.redis.delete(key)

    async def close(self) -> None:
        await self.redis.aclose()