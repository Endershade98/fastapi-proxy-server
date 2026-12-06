from dataclasses import dataclass
from datetime import datetime
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class CacheEntry(Generic[T]):
    """
    Application representation of a cached value.

    The cache adapter is responsible for persistence and expiration.
    """

    key: str
    value: T
    ttl_seconds: int
    created_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("Cache key cannot be empty")

        if (
            isinstance(self.ttl_seconds, bool)
            or not isinstance(self.ttl_seconds, int)
            or self.ttl_seconds <= 0
        ):
            raise ValueError("ttl_seconds must be a positive integer")

        if not isinstance(self.created_at, datetime):
            raise TypeError("created_at must be a datetime")


@dataclass(frozen=True, slots=True)
class CacheResult(Generic[T]):
    """Result of a cache-aside operation."""

    value: T
    from_cache: bool