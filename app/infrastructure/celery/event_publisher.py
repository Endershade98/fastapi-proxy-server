import asyncio
from typing import Any

from app.application.ports.event_publisher import (
    EventPublisherPort,
)
from app.domain.events.rate_limit import RateLimitExceeded
from app.infrastructure.celery.celery_app import celery_app


class CeleryEventPublisher(EventPublisherPort):

    async def publish(self, event: Any) -> None:
        payload = {
            "event_type": event.__class__.__name__,
            "data": self._serialize_event(event),
        }

        await asyncio.to_thread(
            celery_app.send_task,
            "log_event_task",
            args=[payload],
        )

    @staticmethod
    def _serialize_event(
        event: Any,
    ) -> dict[str, Any]:

        if isinstance(event, RateLimitExceeded):
            return {
                "client_ip": event.client_ip.value,
                "quota": {
                    "limit": event.quota.limit,
                    "window_seconds": (
                        event.quota.window_seconds
                    ),
                },
                "occurred_at": (
                    event.occurred_at.isoformat()
                ),
            }

        raise TypeError(
            f"Unsupported event type: "
            f"{type(event).__name__}"
        )