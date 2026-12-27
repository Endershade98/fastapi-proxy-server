import asyncio
from datetime import datetime, timezone

from redis.exceptions import (
    ConnectionError as RedisConnectionError,
    TimeoutError as RedisTimeoutError,
)

from app.application.caching.models import CacheEntry
from app.infrastructure.cache.redis_client import RedisClient
from app.infrastructure.celery.celery_app import celery_app


@celery_app.task(
    name="save_cache",
    autoretry_for=(
        RedisConnectionError,
        RedisTimeoutError,
    ),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)
def save_cache_task(payload: dict):

    async def run() -> None:
        entry = CacheEntry(
            key=payload["key"],
            value=payload["value"],
            ttl_seconds=payload.get("ttl", 60),
            created_at=datetime.now(timezone.utc),
        )

        client = RedisClient()

        try:
            await client.set(entry)
        finally:
            await client.close()

    asyncio.run(run())