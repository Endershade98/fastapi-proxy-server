from typing import Self
from urllib.parse import quote_plus

from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):

    # REDIS SETTINGS
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_URL: str = ""

    # CELERY SETTINGS
    USE_CELERY: bool = True
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""

    # RATE LIMIT SETTINGS
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60

    # MONGODB SETTINGS
    MONGO_DATABASE_NAME: str = "fastapi_proxy_mongo_db"
    MONGO_DATABASE_HOST: str = "localhost"
    MONGO_DATABASE_PORT: int = 27017
    MONGO_DATABASE_USER: str = "proxy_user"
    MONGO_DATABASE_PASSWORD: str = "proxy_password"
    MONGO_URI: str = ""

    # POSTGRESQL SETTINGS
    POSTGRES_DATABASE_NAME: str = "fastapi_proxy_postgres_db"
    POSTGRES_DATABASE_HOST: str = "localhost"
    POSTGRES_DATABASE_PORT: int = 5432
    POSTGRES_DATABASE_USER: str = "proxy_user"
    POSTGRES_DATABASE_PASSWORD: str = "proxy_password"

    # DEBUG
    DEBUG: bool = False

    # SECRETS
    KEY_SECRET: str = "default_secret_key"

    @model_validator(mode="after")
    def build_connection_urls(self) -> Self:

        if not self.REDIS_URL:
            self.REDIS_URL = (
                f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}"
            )

        if not self.CELERY_BROKER_URL:
            self.CELERY_BROKER_URL = self.REDIS_URL

        if not self.CELERY_RESULT_BACKEND:
            self.CELERY_RESULT_BACKEND = self.REDIS_URL

        if not self.MONGO_URI:
            username = quote_plus(self.MONGO_DATABASE_USER)
            password = quote_plus(self.MONGO_DATABASE_PASSWORD)

            self.MONGO_URI = (
                f"mongodb://{username}:{password}"
                f"@{self.MONGO_DATABASE_HOST}"
                f":{self.MONGO_DATABASE_PORT}"
                f"/{self.MONGO_DATABASE_NAME}"
            )

        return self


settings = Settings()