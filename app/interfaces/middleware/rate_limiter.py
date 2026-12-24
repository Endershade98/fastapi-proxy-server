from fastapi import Request, Response, status
from starlette.middleware.base import (
    BaseHTTPMiddleware,
    RequestResponseEndpoint,
)
from starlette.responses import JSONResponse
from starlette.types import ASGIApp

from app.application.security.dtos.rate_limit_result import (
    RateLimitResult,
)
from app.application.security.use_cases.enforce_rate_limit import (
    EnforceRateLimitUseCase,
)
from app.domain.exceptions import InvalidIPError
from app.domain.value_objects.client_ip import ClientIP


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """
    HTTP adapter responsible for enforcing application-level
    rate-limit decisions.

    Client identification and HTTP response mapping belong
    to the interface layer. Quota evaluation and domain event
    publication are delegated to the application use case.
    """

    def __init__(
        self,
        app: ASGIApp,
        rate_limit_use_case: EnforceRateLimitUseCase,
    ) -> None:
        super().__init__(app)
        self._rate_limit_use_case = rate_limit_use_case

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:

        try:
            client_ip = self._resolve_client_ip(request)

        except InvalidIPError:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "detail": "Invalid client IP address",
                },
            )

        result = await self._rate_limit_use_case.execute(
            client_ip=client_ip,
        )

        headers = self._build_headers(result)

        if not result.allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                },
                headers=headers,
            )

        response = await call_next(request)
        response.headers.update(headers)

        return response

    @staticmethod
    def _resolve_client_ip(request: Request) -> ClientIP:
        """
        Resolve the client address from the ASGI request scope.

        Forwarded headers must be handled by a trusted proxy
        configuration rather than accepted directly.
        """

        if request.client is None:
            raise InvalidIPError("missing")

        return ClientIP(request.client.host)

    @staticmethod
    def _build_headers(
        result: RateLimitResult,
    ) -> dict[str, str]:
        """
        Translate an application rate-limit result into
        HTTP response headers.
        """

        headers = {
            "X-RateLimit-Limit": str(result.limit),
            "X-RateLimit-Remaining": str(result.remaining),
            "X-RateLimit-Window": str(result.window_seconds),
        }

        if not result.allowed:
            headers["Retry-After"] = str(
                result.retry_after_seconds
            )

        return headers
