# app/interfaces/api/schemas/proxy.py

from typing import Any

from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
)


class ProxyPayloadSchema(BaseModel):

    url: HttpUrl

    ttl: int = Field(
        default=60,
        gt=0,
        le=86400,
    )

class ProxyResponseSchema(BaseModel):
    url: str
    data: Any
    from_cache: bool

    @classmethod
    def from_result(cls, result):
        return cls(
            url=result.url,
            data=result.data,
            from_cache=result.from_cache
        )