from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from motor.motor_asyncio import AsyncIOMotorClient

from app.config.settings import settings


class MongoDB:

    def __init__(
        self,
        client: AsyncIOMotorClient,
        db_name: str,
    ) -> None:

        self.client = client
        self.db = client[db_name]

    def get_collection(self, name: str):
        return self.db[name]


def build_mongo_client() -> AsyncIOMotorClient:
    return AsyncIOMotorClient(settings.MONGO_URI)


@asynccontextmanager
async def mongo_scope() -> AsyncIterator[MongoDB]:

    client = build_mongo_client()

    try:
        yield MongoDB(
            client=client,
            db_name=settings.MONGO_DATABASE_NAME,
        )
    finally:
        client.close()