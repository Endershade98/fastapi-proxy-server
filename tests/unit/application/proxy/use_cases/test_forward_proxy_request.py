import pytest

from app.application.caching.models import CacheEntry
from app.application.caching.use_cases.get_or_set_cache import GetOrSetCacheUseCase
from app.application.proxy.dtos.request_dto import ProxyRequestDTO
from app.application.proxy.use_cases.forward_proxy_request import (
    ForwardProxyRequestUseCase,
)


class FakeCache:
    def __init__(self):
        self.entries = {}
        self.set_calls = []

    async def get(self, key):
        return self.entries.get(key)

    async def set(self, entry: CacheEntry):
        self.set_calls.append(entry)
        self.entries[entry.key] = entry

    async def delete(self, key):
        self.entries.pop(key, None)


class FakeRemoteResource:
    def __init__(self, value=None, error=None):
        self.value = value
        self.error = error
        self.calls = []

    async def fetch(self, resource):
        self.calls.append(resource)
        if self.error:
            raise self.error
        return self.value


def build_use_case(remote, cache):
    return ForwardProxyRequestUseCase(
        remote_resource=remote,
        cache_use_case=GetOrSetCacheUseCase(cache),
    )


@pytest.mark.asyncio
async def test_cache_miss_fetches_remote_resource_and_returns_response():
    cache = FakeCache()
    remote = FakeRemoteResource({"message": "hello"})
    use_case = build_use_case(remote, cache)
    request = ProxyRequestDTO("https://example.test/data", ttl_seconds=25)

    response = await use_case.execute(request)

    assert response.url == request.url
    assert response.data == {"message": "hello"}
    assert response.from_cache is False
    assert remote.calls == [request.url]
    assert len(cache.set_calls) == 1
    assert cache.set_calls[0].ttl_seconds == 25


@pytest.mark.asyncio
async def test_second_request_is_served_from_cache_without_remote_fetch():
    cache = FakeCache()
    remote = FakeRemoteResource({"version": 1})
    use_case = build_use_case(remote, cache)
    request = ProxyRequestDTO("https://example.test/data")

    first = await use_case.execute(request)
    second = await use_case.execute(request)

    assert first.from_cache is False
    assert second.from_cache is True
    assert second.data == {"version": 1}
    assert remote.calls == [request.url]


@pytest.mark.asyncio
async def test_remote_failure_is_propagated_and_not_cached():
    cache = FakeCache()
    remote = FakeRemoteResource(error=RuntimeError("upstream unavailable"))
    use_case = build_use_case(remote, cache)

    with pytest.raises(RuntimeError, match="upstream unavailable"):
        await use_case.execute(ProxyRequestDTO("https://example.test"))

    assert remote.calls == ["https://example.test"]
    assert cache.set_calls == []


@pytest.mark.asyncio
async def test_rejects_input_that_is_not_proxy_request_dto():
    use_case = build_use_case(FakeRemoteResource("value"), FakeCache())

    with pytest.raises(TypeError, match="ProxyRequestDTO"):
        await use_case.execute("https://example.test")
