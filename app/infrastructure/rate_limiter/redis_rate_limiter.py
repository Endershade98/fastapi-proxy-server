from app.application.ports.rate_limiter import RateLimiterPort
from app.infrastructure.cache.redis_client import RedisClient


class RedisRateLimiter(RateLimiterPort):

    def __init__(self, redis_client: RedisClient) -> None:
        self._redis = redis_client

    async def increment(
        self,
        key: str,
        window_seconds: int,
    ) -> int:

        return await self._redis.increment_with_expiry(
            key=key,
            window_seconds=window_seconds,
        )