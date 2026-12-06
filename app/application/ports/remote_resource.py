from abc import ABC, abstractmethod
from typing import Any


class RemoteResourcePort(ABC):
    """
    Outbound port for retrieving remote resources.

    HTTP clients and external communication protocols belong to
    infrastructure.
    """

    @abstractmethod
    async def fetch(self, resource: str) -> Any:
        raise NotImplementedError