from dataclasses import FrozenInstanceError

import pytest

from app.application.proxy.dtos.request_dto import ProxyRequestDTO
from app.application.proxy.dtos.response_dto import ProxyResponseDTO


def test_proxy_request_defaults_ttl():
    request = ProxyRequestDTO(url="https://example.test/resource")

    assert request.url == "https://example.test/resource"
    assert request.ttl_seconds == 60


def test_proxy_request_preserves_explicit_ttl():
    request = ProxyRequestDTO("https://example.test", 15)

    assert request.ttl_seconds == 15


@pytest.mark.parametrize("url", ["", "   ", None])
def test_proxy_request_rejects_missing_url(url):
    with pytest.raises(ValueError):
        ProxyRequestDTO(url=url)


@pytest.mark.parametrize("ttl", [0, -1, True, 1.5, "60"])
def test_proxy_request_rejects_invalid_ttl(ttl):
    with pytest.raises(ValueError):
        ProxyRequestDTO("https://example.test", ttl)


def test_proxy_request_is_immutable():
    request = ProxyRequestDTO("https://example.test")

    with pytest.raises(FrozenInstanceError):
        request.url = "https://other.test"


def test_proxy_response_preserves_output():
    response = ProxyResponseDTO(
        url="https://example.test",
        data={"ok": True},
        from_cache=True,
    )

    assert response.url == "https://example.test"
    assert response.data == {"ok": True}
    assert response.from_cache is True


def test_proxy_response_is_immutable():
    response = ProxyResponseDTO("https://example.test", {}, False)

    with pytest.raises(FrozenInstanceError):
        response.from_cache = True
