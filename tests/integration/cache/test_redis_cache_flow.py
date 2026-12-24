
from datetime import datetime, timezone
from uuid import uuid4

import pytest
import pytest_asyncio

from app.application.caching.models import CacheEntry
from app.infrastructure.cache.cache_service import CacheService
from app.infrastructure.cache.redis_client import RedisClient


@pytest_asyncio.fixture
async def redis_client():
    redis = RedisClient()

    try:
        yield redis
    finally:
        await redis.close()


@pytest_asyncio.fixture
async def cache(redis_client):
    return CacheService(redis_client)


@pytest_asyncio.fixture
async def cache_key(cache):
    key = f"integration:test:cache:{uuid4().hex}"

    try:
        yield key
    finally:
        await cache.delete(key)


@pytest.mark.asyncio
async def test_cache_roundtrip(cache, cache_key):
    # Arrange
    created_at = datetime.now(timezone.utc)

    entry = CacheEntry(
        key=cache_key,
        value={"a": 1},
        ttl_seconds=60,
        created_at=created_at,
    )

    # Act
    await cache.set(entry)

    result = await cache.get(cache_key)

    # Assert
    assert result is not None
    assert result.key == entry.key
    assert result.value == entry.value
    assert result.ttl_seconds == entry.ttl_seconds
    assert result.created_at == entry.created_at
