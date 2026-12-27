from collections.abc import AsyncIterator

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config.settings import settings


DATABASE_URL = URL.create(
    drivername="postgresql+asyncpg",
    username=settings.POSTGRES_DATABASE_USER,
    password=settings.POSTGRES_DATABASE_PASSWORD,
    host=settings.POSTGRES_DATABASE_HOST,
    port=int(settings.POSTGRES_DATABASE_PORT),
    database=settings.POSTGRES_DATABASE_NAME,
)


engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    hide_parameters=True,
)


async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with async_session() as session:
        yield session


async def close_postgres_resources() -> None:
    await engine.dispose()