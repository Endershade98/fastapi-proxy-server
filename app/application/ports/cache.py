from abc import ABC, abstractmethod
from typing import Any

from app.application.caching.models import CacheEntry


class CachePort(ABC):
    """
    Outbound port for cache storage.

    Infrastructure adapters implement this contract.
    """

    @abstractmethod
    async def get(self, key: str) -> CacheEntry[Any] | None:
        raise NotImplementedError

    @abstractmethod
    async def set(self, entry: CacheEntry[Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, key: str) -> None:
        raise NotImplementedError