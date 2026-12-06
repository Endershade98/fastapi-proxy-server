from abc import ABC, abstractmethod
from typing import Any


class TaskDispatcherPort(ABC):
    """
    Outbound port for dispatching asynchronous tasks.

    The application contract does not expose a specific task broker.
    """

    @abstractmethod
    async def dispatch(
        self,
        task: str,
        payload: dict[str, Any],
    ) -> str:
        raise NotImplementedError