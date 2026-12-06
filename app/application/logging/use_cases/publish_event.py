from typing import Any

from app.application.ports.event_publisher import EventPublisherPort


class PublishEventUseCase:
    """
    Publishes an application or domain event through the configured port.

    Event serialization and persistence belong to infrastructure adapters.
    """

    def __init__(self, publisher: EventPublisherPort) -> None:
        self._publisher = publisher

    async def execute(self, event: Any) -> None:
        if event is None:
            raise ValueError("event cannot be None")

        await self._publisher.publish(event)