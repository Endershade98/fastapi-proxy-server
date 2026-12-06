from dataclasses import FrozenInstanceError

import pytest

from app.application.security.dtos.rate_limit_result import RateLimitResult


def valid_result(**overrides):
    values = {
        "allowed": True,
        "limit": 100,
        "remaining": 99,
        "retry_after_seconds": 0,
        "window_seconds": 60,
    }
    values.update(overrides)
    return RateLimitResult(**values)


def test_rate_limit_result_exposes_all_fields():
    result = valid_result()

    assert result.allowed is True
    assert result.limit == 100
    assert result.remaining == 99
    assert result.retry_after_seconds == 0
    assert result.window_seconds == 60


@pytest.mark.parametrize(
    "field,value",
    [
        ("limit", 0),
        ("remaining", -1),
        ("retry_after_seconds", -1),
        ("window_seconds", 0),
    ],
)
def test_rate_limit_result_rejects_invalid_numeric_bounds(field, value):
    with pytest.raises(ValueError):
        valid_result(**{field: value})


def test_rate_limit_result_is_immutable():
    result = valid_result()

    with pytest.raises(FrozenInstanceError):
        result.allowed = False
