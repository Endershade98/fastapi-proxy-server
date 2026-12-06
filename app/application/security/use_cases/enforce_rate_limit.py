from datetime import datetime, timezone

from app.application.ports.event_publisher import EventPublisherPort
from app.application.ports.rate_limiter import RateLimiterPort
from app.application.security.dtos.rate_limit_result import (
    RateLimitResult,
)
from app.domain.events.rate_limit import RateLimitExceeded
from app.domain.policies.rate_limit_policy import RateLimitPolicy
from app.domain.value_objects.client_ip import ClientIP
from app.domain.value_objects.request_quota import RequestQuota


class EnforceRateLimitUseCase:
    """
    Coordinates rate-limit state and domain policy evaluation.

    Responsibilities:
    - identify the client through the ClientIP value object;
    - retrieve the current request count through the rate-limiter port;
    - evaluate the domain policy;
    - publish a domain event when the quota is exceeded;
    - return an application result.
    """

    KEY_PREFIX = "rate-limit"

    def __init__(
        self,
        rate_limiter: RateLimiterPort,
        policy: RateLimitPolicy,
        event_publisher: EventPublisherPort,
    ) -> None:
        self._rate_limiter = rate_limiter
        self._policy = policy
        self._event_publisher = event_publisher

    async def execute(self, client_ip: ClientIP) -> RateLimitResult:

        if not isinstance(client_ip, ClientIP):
            raise TypeError("client_ip must be a ClientIP")

        key = f"{self.KEY_PREFIX}:{client_ip.value}"

        count = await self._rate_limiter.increment(
            key=key,
            window_seconds=self._policy.window_seconds,
        )

        decision = self._policy.evaluate(count)

        if not decision.allowed:
            event = RateLimitExceeded(
                client_ip=client_ip,
                quota=RequestQuota(
                    limit=self._policy.limit,
                    window_seconds=self._policy.window_seconds,
                ),
                occurred_at=datetime.now(timezone.utc),
            )

            await self._event_publisher.publish(event)

        return RateLimitResult(
            allowed=decision.allowed,
            limit=self._policy.limit,
            remaining=decision.remaining,
            retry_after_seconds=decision.retry_after_seconds,
            window_seconds=self._policy.window_seconds,
        )