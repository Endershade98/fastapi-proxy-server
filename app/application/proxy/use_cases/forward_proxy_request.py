from app.application.caching.use_cases.get_or_set_cache import (
    GetOrSetCacheUseCase,
)
from app.application.ports.remote_resource import RemoteResourcePort
from app.application.proxy.dtos.request_dto import ProxyRequestDTO
from app.application.proxy.dtos.response_dto import ProxyResponseDTO


class ForwardProxyRequestUseCase:
    """
    Orchestrates remote resource retrieval and cache-aside behavior.
    """

    def __init__(
        self,
        remote_resource: RemoteResourcePort,
        cache_use_case: GetOrSetCacheUseCase,
    ) -> None:
        self._remote_resource = remote_resource
        self._cache_use_case = cache_use_case

    async def execute(
        self,
        request: ProxyRequestDTO,
    ) -> ProxyResponseDTO:

        if not isinstance(request, ProxyRequestDTO):
            raise TypeError("request must be a ProxyRequestDTO")

        cache_result = await self._cache_use_case.execute(
            key=request.url,
            ttl_seconds=request.ttl_seconds,
            supplier=lambda: self._remote_resource.fetch(request.url),
        )

        return ProxyResponseDTO(
            url=request.url,
            data=cache_result.value,
            from_cache=cache_result.from_cache,
        )