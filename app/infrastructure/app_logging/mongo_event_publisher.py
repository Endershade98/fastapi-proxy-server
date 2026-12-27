from typing import Any

from app.application.ports.event_publisher import (
    EventPublisherPort,
)
from app.domain.events.rate_limit import (
    RateLimitExceeded,
)
from app.infrastructure.db.mongodb import mongo_scope


class MongoEventPublisher(EventPublisherPort):

    async def publish(self, event: Any) -> None:

        if isinstance(event, RateLimitExceeded):
            async with mongo_scope() as mongo:
                collection = mongo.get_collection(
                     "request_logs",
                )

                await collection.insert_one(
                    {
                        "event_type": "RateLimitExceeded",
                        "client_ip": str(event.client_ip),
                        "limit": event.quota.limit,
                        "window_seconds": (
                            event.quota.window_seconds
                        ),
                        "occurred_at": event.occurred_at,
                    }
                )