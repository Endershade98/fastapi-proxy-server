from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from app.application.caching.models import CacheEntry, CacheResult


def test_cache_entry_preserves_its_values():
    created_at = datetime.now(timezone.utc)
    entry = CacheEntry("resource:key", {"value": 1}, 60, created_at)

    assert entry.key == "resource:key"
    assert entry.value == {"value": 1}
    assert entry.ttl_seconds == 60
    assert entry.created_at is created_at


@pytest.mark.parametrize("key", ["", "   ", None])
def test_cache_entry_rejects_empty_or_non_string_key(key):
    with pytest.raises(ValueError):
        CacheEntry(key, "value", 60, datetime.now(timezone.utc))


@pytest.mark.parametrize("ttl", [0, -1, True, 1.5, "60"])
def test_cache_entry_rejects_invalid_ttl(ttl):
    with pytest.raises(ValueError):
        CacheEntry("key", "value", ttl, datetime.now(timezone.utc))


def test_cache_entry_requires_datetime():
    with pytest.raises(TypeError):
        CacheEntry("key", "value", 60, "2026-01-01")


def test_cache_entry_is_immutable():
    entry = CacheEntry("key", "value", 60, datetime.now(timezone.utc))

    with pytest.raises(FrozenInstanceError):
        entry.key = "other"


def test_cache_result_preserves_value_and_cache_origin():
    result = CacheResult({"cached": True}, True)

    assert result.value == {"cached": True}
    assert result.from_cache is True
