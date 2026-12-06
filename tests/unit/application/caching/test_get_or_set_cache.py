from datetime import datetime, timezone

import pytest

from app.application.caching.models import CacheEntry
from app.application.caching.use_cases.get_or_set_cache import GetOrSetCacheUseCase


class FakeCache:
    def __init__(self):
        self.entries = {}
        self.get_calls = []
        self.set_calls = []
        self.delete_calls = []

    async def get(self, key):
        self.get_calls.append(key)
        return self.entries.get(key)

    async def set(self, entry):
        self.set_calls.append(entry)
        self.entries[entry.key] = entry

    async def delete(self, key):
        self.delete_calls.append(key)
        self.entries.pop(key, None)


@pytest.mark.asyncio
async def test_cache_hit_returns_value_without_calling_supplier_or_writing():
    cache = FakeCache()
    cache.entries["key"] = CacheEntry(
        "key", {"source": "cache"}, 60, datetime.now(timezone.utc)
    )
    use_case = GetOrSetCacheUseCase(cache)
    supplier_calls = 0

    async def supplier():
        nonlocal supplier_calls
        supplier_calls += 1
        return {"source": "remote"}

    result = await use_case.execute("key", supplier, 30)

    assert result.value == {"source": "cache"}
    assert result.from_cache is True
    assert supplier_calls == 0
    assert cache.get_calls == ["key"]
    assert cache.set_calls == []


@pytest.mark.asyncio
async def test_cache_miss_loads_and_stores_value():
    cache = FakeCache()
    use_case = GetOrSetCacheUseCase(cache)

    async def supplier():
        return {"source": "remote"}

    result = await use_case.execute("key", supplier, 45)

    assert result.value == {"source": "remote"}
    assert result.from_cache is False
    assert cache.get_calls == ["key"]
    assert len(cache.set_calls) == 1

    stored = cache.set_calls[0]
    assert stored.key == "key"
    assert stored.value == {"source": "remote"}
    assert stored.ttl_seconds == 45
    assert stored.created_at.tzinfo is not None


@pytest.mark.asyncio
async def test_supplier_is_invoked_once_on_cache_miss():
    cache = FakeCache()
    use_case = GetOrSetCacheUseCase(cache)
    calls = 0

    async def supplier():
        nonlocal calls
        calls += 1
        return "value"

    await use_case.execute("key", supplier)

    assert calls == 1


@pytest.mark.asyncio
async def test_supplier_exception_is_propagated_and_nothing_is_cached():
    cache = FakeCache()
    use_case = GetOrSetCacheUseCase(cache)

    async def supplier():
        raise RuntimeError("remote failure")

    with pytest.raises(RuntimeError, match="remote failure"):
        await use_case.execute("key", supplier)

    assert cache.set_calls == []


@pytest.mark.asyncio
async def test_cache_read_exception_is_propagated():
    class FailingCache(FakeCache):
        async def get(self, key):
            raise RuntimeError("cache read failed")

    async def supplier():
        return "value"

    with pytest.raises(RuntimeError, match="cache read failed"):
        await GetOrSetCacheUseCase(FailingCache()).execute("key", supplier)

@pytest.mark.asyncio
async def test_cache_write_exception_is_propagated():
    class FailingCache(FakeCache):
        async def set(self, entry):
            raise RuntimeError("cache write failed")

    async def supplier():
        return "value"

    with pytest.raises(RuntimeError, match="cache write failed"):
        await GetOrSetCacheUseCase(FailingCache()).execute("key", supplier)


@pytest.mark.asyncio
@pytest.mark.parametrize("key", ["", "   ", None])
async def test_rejects_invalid_key_before_accessing_cache(key):
    cache = FakeCache()

    async def supplier():
        return "value"

    with pytest.raises(ValueError):
        await GetOrSetCacheUseCase(cache).execute(key, supplier)

    assert cache.get_calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("ttl", [0, -1, True, 1.5, "60"])
async def test_rejects_invalid_ttl_before_accessing_cache(ttl):
    cache = FakeCache()

    async def supplier():
        return "value"

    with pytest.raises(ValueError):
        await GetOrSetCacheUseCase(cache).execute("key", supplier, ttl)

    assert cache.get_calls == []


@pytest.mark.asyncio
async def test_rejects_non_callable_supplier():
    cache = FakeCache()

    with pytest.raises(TypeError, match="supplier must be callable"):
        await GetOrSetCacheUseCase(cache).execute("key", None)

    assert cache.get_calls == []
