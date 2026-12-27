from typing import Any

import httpx

from app.application.ports.remote_resource import (
    RemoteResourcePort,
)


class HttpClient(RemoteResourcePort):

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = (
            httpx.AsyncClient(timeout=3)
            if client is None
            else client
        )

    async def fetch(self, resource: str) -> Any:
        response = await self._client.get(resource)
        response.raise_for_status()

        content_type = response.headers.get(
            "content-type",
            "",
        )

        if "application/json" in content_type:
            return response.json()

        return response.text

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()