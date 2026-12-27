import asyncio

import httpx

from app.infrastructure.celery.celery_app import celery_app
from app.infrastructure.clients.http_client import HttpClient


@celery_app.task(
    name="retry_proxy_request",
    autoretry_for=(httpx.TransportError,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)
def retry_proxy_request_task(url: str):

    async def run():
        client = HttpClient()

        try:
            return await client.fetch(url)
        finally:
            await client.close()

    return asyncio.run(run())