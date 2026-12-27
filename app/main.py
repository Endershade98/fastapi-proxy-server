from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.bootstrap.container import (
    close_application_resources,
    get_rate_limit_use_case,
)
from app.bootstrap.dummies import DummyEventPublisher
from app.interfaces.api.router import router
from app.interfaces.middleware.rate_limiter import (
    RateLimiterMiddleware,
)


def create_app(testing: bool = False) -> FastAPI:

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            yield
        finally:
            await close_application_resources()

    app = FastAPI(lifespan=lifespan)

    publisher = (
        DummyEventPublisher()
        if testing
        else None
    )

    rate_limit_use_case = get_rate_limit_use_case(
        event_publisher=publisher,
    )

    app.add_middleware(
        RateLimiterMiddleware,
        rate_limit_use_case=rate_limit_use_case,
    )

    app.include_router(router)

    return app