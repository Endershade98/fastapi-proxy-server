from unittest.mock import AsyncMock

import pytest

from app.application.security.use_cases.enforce_rate_limit import (
    EnforceRateLimitUseCase,
)
from app.domain.events.rate_limit import RateLimitExceeded
from app.domain.policies.rate_limit_policy import RateLimitPolicy
from app.domain.value_objects.client_ip import ClientIP
from app.domain.value_objects.request_quota import RequestQuota


class FakeRateLimiter:
    def __init__(self, count):
        self.count = count
        self.calls = []

    async def increment(self, key, window_seconds):
        self.calls.append((key, window_seconds))
        return self.count


class FakeEventPublisher:
    def __init__(self):
        self.events = []

    async def publish(self, event):
        self.events.append(event)


@pytest.fixture
def policy():
    return RateLimitPolicy(RequestQuota(limit=100, window_seconds=60))


@pytest.mark.asyncio
async def test_allows_request_and_does_not_publish_event(policy):
    limiter = FakeRateLimiter(count=1)
    publisher = FakeEventPublisher()
    client_ip = ClientIP("127.0.0.1")

    result = await EnforceRateLimitUseCase(limiter, policy, publisher).execute(client_ip)

    assert result.allowed is True
    assert result.limit == 100
    assert result.remaining == 99
    assert result.retry_after_seconds == 0
    assert result.window_seconds == 60
    assert limiter.calls == [("rate-limit:127.0.0.1", 60)]
    assert publisher.events == []


@pytest.mark.asyncio
async def test_request_at_exact_limit_is_allowed(policy):
    limiter = FakeRateLimiter(count=100)
    publisher = FakeEventPublisher()

    result = await EnforceRateLimitUseCase(
        limiter, policy, publisher
    ).execute(ClientIP("127.0.0.1"))

    assert result.allowed is True
    assert result.remaining == 0
    assert publisher.events == []


@pytest.mark.asyncio
async def test_exceeded_quota_publishes_domain_event(policy):
    limiter = FakeRateLimiter(count=101)
    publisher = FakeEventPublisher()
    client_ip = ClientIP("192.168.1.10")

    result = await EnforceRateLimitUseCase(
        limiter, policy, publisher
    ).execute(client_ip)

    assert result.allowed is False
    assert result.limit == 100
    assert result.remaining == 0
    assert result.retry_after_seconds == 60
    assert result.window_seconds == 60
    assert limiter.calls == [("rate-limit:192.168.1.10", 60)]

    assert len(publisher.events) == 1
    event = publisher.events[0]
    assert isinstance(event, RateLimitExceeded)
    assert event.client_ip == client_ip
    assert event.quota == RequestQuota(limit=100, window_seconds=60)
    assert event.occurred_at.tzinfo is not None


@pytest.mark.asyncio
async def test_rejects_non_client_ip():
    limiter = FakeRateLimiter(count=1)
    publisher = FakeEventPublisher()
    use_case = EnforceRateLimitUseCase(
        limiter, RateLimitPolicy(RequestQuota(10, 60)), publisher
    )

    with pytest.raises(TypeError, match="ClientIP"):
        await use_case.execute("127.0.0.1")

    assert limiter.calls == []
    assert publisher.events == []


@pytest.mark.asyncio
async def test_rate_limiter_failure_is_propagated(policy):
    class FailingLimiter:
        async def increment(self, key, window_seconds):
            raise RuntimeError("counter unavailable")

    publisher = FakeEventPublisher()
    use_case = EnforceRateLimitUseCase(FailingLimiter(), policy, publisher)

    with pytest.raises(RuntimeError, match="counter unavailable"):
        await use_case.execute(ClientIP("127.0.0.1"))

    assert publisher.events == []


@pytest.mark.asyncio
async def test_event_publisher_failure_is_propagated_when_limit_exceeded(policy):
    publisher = FakeEventPublisher()
    publisher.publish = AsyncMock(side_effect=RuntimeError("event broker unavailable"))
    use_case = EnforceRateLimitUseCase(FakeRateLimiter(101), policy, publisher)

    with pytest.raises(RuntimeError, match="event broker unavailable"):
        await use_case.execute(ClientIP("127.0.0.1"))

    publisher.publish.assert_awaited_once()
