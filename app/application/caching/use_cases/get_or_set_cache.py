from datetime import datetime, timezone
from typing import Awaitable, Callable, TypeVar

from app.application.caching.models import CacheEntry, CacheResult
from app.application.ports.cache import CachePort

T = TypeVar("T")


class GetOrSetCacheUseCase:
    """
    Implements the cache-aside application workflow.

    A cache hit returns the stored value.
    A cache miss invokes the supplier and stores its result.
    """

    def __init__(self, cache: CachePort) -> None:
        self._cache = cache

    async def execute(
        self,
        key: str,
        supplier: Callable[[], Awaitable[T]],
        ttl_seconds: int = 60,
    ) -> CacheResult[T]:

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Cache key cannot be empty")

        if (
            isinstance(ttl_seconds, bool)
            or not isinstance(ttl_seconds, int)
            or ttl_seconds <= 0
        ):
            raise ValueError("ttl_seconds must be a positive integer")

        if not callable(supplier):
            raise TypeError("supplier must be callable")

        cached_entry = await self._cache.get(key)

        if cached_entry is not None:
            return CacheResult(
                value=cached_entry.value,
                from_cache=True,
            )

        value = await supplier()

        entry = CacheEntry(
            key=key,
            value=value,
            ttl_seconds=ttl_seconds,
            created_at=datetime.now(timezone.utc),
        )

        await self._cache.set(entry)

        return CacheResult(
            value=value,
            from_cache=False,
        )