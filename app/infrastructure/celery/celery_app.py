from celery import Celery

from app.config.settings import settings


celery_app = Celery(
    "proxy_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.infrastructure.celery.tasks.task_events",
        "app.infrastructure.celery.tasks.log_tasks",
        "app.infrastructure.celery.tasks.cache_tasks",
        "app.infrastructure.celery.tasks.retry_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
)