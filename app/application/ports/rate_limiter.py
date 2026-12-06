from abc import ABC, abstractmethod


class RateLimiterPort(ABC):
    """
    Outbound port for rate-limit counter storage.

    The implementation must increment the counter and establish its
    expiration according to the supplied window.

    The application does not know which storage technology is used.
    """

    @abstractmethod
    async def increment(
        self,
        key: str,
        window_seconds: int,
    ) -> int:
        raise NotImplementedError