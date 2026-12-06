from typing import Any, Protocol


class EventPublisherPort(Protocol):
    """
    Outbound port for publishing domain and application events.

    Implementations may use a message broker, database or another
    external publishing mechanism.
    """

    async def publish(self, event: Any) -> None:
        ...