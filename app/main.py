from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.bootstrap.container import get_rate_limit_use_case
from app.bootstrap.dummies import DummyEventPublisher
from app.infrastructure.cache.redis_client import RedisClient
from app.interfaces.api.router import router
from app.interfaces.middleware.rate_limiter import (
    RateLimiterMiddleware,
)


def create_app(testing: bool = False) -> FastAPI:

    redis_client = RedisClient()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

        # CLEAN SHUTDOWN
        try:
            await redis_client.close()
        except Exception:
            pass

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