import pytest

from app.application.logging.use_cases.publish_event import PublishEventUseCase


class FakePublisher:
    def __init__(self):
        self.events = []

    async def publish(self, event):
        self.events.append(event)


@pytest.mark.asyncio
async def test_publishes_event_through_port():
    publisher = FakePublisher()
    event = {"type": "example", "payload": 123}

    await PublishEventUseCase(publisher).execute(event)

    assert publisher.events == [event]


@pytest.mark.asyncio
async def test_rejects_none_event_without_publishing():
    publisher = FakePublisher()

    with pytest.raises(ValueError, match="event cannot be None"):
        await PublishEventUseCase(publisher).execute(None)

    assert publisher.events == []


@pytest.mark.asyncio
async def test_propagates_publisher_failure():
    class FailingPublisher:
        async def publish(self, event):
            raise RuntimeError("publish failed")

    with pytest.raises(RuntimeError, match="publish failed"):
        await PublishEventUseCase(FailingPublisher()).execute({"type": "example"})
