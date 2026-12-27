import asyncio
from uuid import uuid4

import pytest
import pytest_asyncio

from app.infrastructure.cache.redis_client import RedisClient
from app.infrastructure.rate_limiter.redis_rate_limiter import (
    RedisRateLimiter,
)


@pytest_asyncio.fixture
async def redis_client():
    redis = RedisClient()

    try:
        assert await asyncio.wait_for(
            redis.redis.ping(),
            timeout=5,
        ) is True

        yield redis

    finally:
        await redis.close()


@pytest_asyncio.fixture
async def limiter(redis_client):
    return RedisRateLimiter(
        redis_client=redis_client,
    )


@pytest_asyncio.fixture
async def counter_key(redis_client):
    key = f"integration:test:rate-limit:{uuid4().hex}"

    try:
        yield key
    finally:
        await redis_client.delete(key)


@pytest.mark.asyncio
async def test_rate_limiter_increments_counter(
    limiter,
    counter_key,
):
    # Act
    first = await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    second = await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    # Assert
    assert first == 1
    assert second == 2


@pytest.mark.asyncio
async def test_rate_limiter_sets_expiration(
    limiter,
    counter_key,
    redis_client,
):
    # Act
    count = await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    ttl = await redis_client.get_ttl(counter_key)

    # Assert
    assert count == 1
    assert ttl is not None
    assert 0 < ttl <= 60


@pytest.mark.asyncio
async def test_rate_limiter_preserves_existing_expiration(
    limiter,
    counter_key,
    redis_client,
):
    # Arrange
    await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    assert await redis_client.redis.pexpire(
        counter_key,
        10_000,
    )

    ttl_before = await redis_client.redis.pttl(
        counter_key,
    )

    assert 0 < ttl_before <= 10_000

    # Act
    count = await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    ttl_after = await redis_client.redis.pttl(
        counter_key,
    )

    # Assert
    assert count == 2
    assert 0 < ttl_after <= ttl_before


@pytest.mark.asyncio
async def test_rate_limiter_recovers_missing_expiration(
    limiter,
    counter_key,
    redis_client,
):
    # Arrange
    await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    assert await redis_client.redis.persist(
        counter_key,
    )

    assert await redis_client.redis.ttl(
        counter_key,
    ) == -1

    # Act
    count = await limiter.increment(
        key=counter_key,
        window_seconds=60,
    )

    ttl = await redis_client.get_ttl(counter_key)

    # Assert
    assert count == 2
    assert ttl is not None
    assert 0 < ttl <= 60


@pytest.mark.asyncio
async def test_rate_limiter_concurrent_increments_are_atomic(
    limiter,
    counter_key,
    redis_client,
):
    # Arrange
    concurrency = 200
    window_seconds = 60

    # Act
    results = await asyncio.wait_for(
        asyncio.gather(
            *(
                limiter.increment(
                    key=counter_key,
                    window_seconds=window_seconds,
                )
                for _ in range(concurrency)
            )
        ),
        timeout=15,
    )

    # Assert
    assert sorted(results) == list(
        range(1, concurrency + 1)
    )

    stored_value = await redis_client.redis.get(
        counter_key,
    )

    assert stored_value is not None
    assert int(stored_value) == concurrency

    ttl = await redis_client.get_ttl(counter_key)

    assert ttl is not None
    assert 0 < ttl <= window_seconds